import json, os, uuid
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from typing import Literal
from fastapi import FastAPI, Depends, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select, func, text, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DBSession
from .db import Session
from .models import Subject, Task, StudySession, Interval, Timer, Settings, FinishKey, Goal, Milestone, ScheduleRule, Review, Reminder, now
from .schedule import task_snapshot, plan_reschedule
from .backup import parse_backup, digest, counts
from .csv_transfer import write_tasks_csv, parse_tasks_csv, csv_digest

app=FastAPI(title='StudyFlow API')
app.add_middleware(CORSMiddleware,allow_origins=os.getenv('CORS_ORIGINS','http://localhost:5173').split(','),allow_methods=['*'],allow_headers=['*'])
KST=ZoneInfo('Asia/Seoul')
def db():
    with Session() as s: yield s
def fail(message,status=400): raise HTTPException(status,detail={'code':'error','message':message})
def get(s,model,id):
    value=s.get(model,id)
    if not value: fail('대상을 찾을 수 없습니다.',404)
    return value
def dump(o): return {c.name:getattr(o,c.name) for c in o.__table__.columns}
def save(s,o):
    try: s.add(o); s.commit(); s.refresh(o); return dump(o)
    except IntegrityError: s.rollback(); fail('중복되거나 연결된 데이터가 올바르지 않습니다.',409)
def local_day(t): return t.astimezone(KST).date()
def seconds_by_day(s,start,end):
    result={}
    for i in s.scalars(select(Interval).where(Interval.ended_at>start,Interval.started_at<end)):
        a=max(i.started_at,start); b=min(i.ended_at,end)
        while a<b:
            boundary=datetime.combine(local_day(a)+timedelta(days=1),datetime.min.time(),KST).astimezone(timezone.utc)
            stop=min(b,boundary)
            key=local_day(a).isoformat(); result[key]=result.get(key,0)+(stop-a).total_seconds(); a=stop
    return result
class SubjectIn(BaseModel):
    name:str=Field(min_length=1,max_length=80)
    color:str=Field(default='#5b69d6',pattern=r'^#[0-9a-fA-F]{6}$')
    description:str|None=None
class SubjectPatch(BaseModel):
    name:str|None=Field(default=None,min_length=1,max_length=80)
    color:str|None=Field(default=None,pattern=r'^#[0-9a-fA-F]{6}$')
    description:str|None=None
class TaskIn(BaseModel):
    subject_id:str
    title:str=Field(min_length=1,max_length=160)
    scheduled_date:date
    estimated_minutes:int=Field(ge=1,le=1440)
    priority:Literal['low','medium','high']='medium'
    status:Literal['todo','in_progress','done']='todo'
    description:str|None=None
class TaskPatch(BaseModel):
    subject_id:str|None=None
    title:str|None=Field(default=None,min_length=1,max_length=160)
    scheduled_date:date|None=None
    estimated_minutes:int|None=Field(default=None,ge=1,le=1440)
    priority:Literal['low','medium','high']|None=None
    status:Literal['todo','in_progress','done']|None=None
    description:str|None=None
class TimerStart(BaseModel):
    subject_id:str
    task_id:str|None=None
    mode:Literal['stopwatch','pomodoro']='stopwatch'
    focus_minutes:int=Field(default=25,ge=1,le=180)
    break_minutes:int=Field(default=5,ge=1,le=60)
class TimerFinish(BaseModel): key:str=Field(min_length=1,max_length=100); note:str|None=None; focus_rating:int|None=Field(default=None,ge=1,le=5)
class Manual(BaseModel):
    subject_id:str; task_id:str|None=None; started_at:datetime; ended_at:datetime
    focus_rating:int|None=Field(default=None,ge=1,le=5); note:str|None=None
class SessionPatch(BaseModel): note:str|None=None; focus_rating:int|None=Field(default=None,ge=1,le=5)
class SettingsPatch(BaseModel):
    daily_target_minutes:int|None=Field(default=None,ge=1,le=1440)
    theme:Literal['light','dark','system']|None=None
    subject_sort:Literal['name','created']|None=None
    browser_reminders_enabled:bool|None=None
class GoalIn(BaseModel):
    title:str=Field(min_length=1,max_length=160)
    description:str|None=None
    start_date:date
    target_date:date
    status:Literal['active','completed','paused']='active'
class GoalPatch(BaseModel):
    title:str|None=Field(default=None,min_length=1,max_length=160)
    description:str|None=None
    start_date:date|None=None
    target_date:date|None=None
    status:Literal['active','completed','paused']|None=None
class MilestoneIn(BaseModel):
    title:str=Field(min_length=1,max_length=160)
    sort_order:int=0
class MilestonePatch(BaseModel):
    title:str|None=Field(default=None,min_length=1,max_length=160)
    sort_order:int|None=None
    is_completed:bool|None=None
class ScheduleRuleIn(BaseModel):
    subject_id:str
    title:str=Field(min_length=1,max_length=160)
    description:str|None=None
    estimated_minutes:int=Field(ge=1,le=1440)
    priority:Literal['low','medium','high']='medium'
    weekdays_mask:int=Field(ge=1,le=127)
    start_date:date
    end_date:date
class ReviewIn(BaseModel):
    review_date:date
    content:str=Field(min_length=1,max_length=5000)
class ReviewPatch(BaseModel):
    content:str=Field(min_length=1,max_length=5000)
class RescheduleIn(BaseModel):
    base_date:date
    end_date:date
    daily_capacity_minutes:int=Field(ge=1,le=1440)
    weekdays_mask:int=Field(default=127,ge=1,le=127)
class RescheduleApply(RescheduleIn):
    expected_snapshot:str=Field(pattern=r'^[0-9a-f]{64}$')
class ReminderIn(BaseModel):
    subject_id:str
    task_id:str|None=None
    title:str=Field(min_length=1,max_length=160)
    due_date:date
    repeat_days:int|None=Field(default=None,ge=1,le=365)
class ReminderPatch(BaseModel):
    title:str|None=Field(default=None,min_length=1,max_length=160)
    due_date:date|None=None
    repeat_days:int|None=Field(default=None,ge=1,le=365)
    is_active:bool|None=None
class ReminderComplete(BaseModel):
    expected_due_date:date
class ImportPreview(BaseModel):
    backup:dict
class ImportApply(ImportPreview):
    expected_current_digest:str=Field(pattern=r'^[0-9a-f]{64}$')
    expected_backup_digest:str=Field(pattern=r'^[0-9a-f]{64}$')
    confirmation:Literal['REPLACE']
class CsvImportPreview(BaseModel):
    csv_text:str
class CsvImportApply(CsvImportPreview):
    expected_current_digest:str=Field(pattern=r'^[0-9a-f]{64}$')
    expected_csv_digest:str=Field(pattern=r'^[0-9a-f]{64}$')
    confirmation:Literal['APPEND']
@app.get('/health')
def health(): return {'ok':True}
@app.get('/api/v1/subjects')
def subjects(s:DBSession=Depends(db)):
    order=Subject.created_at if settings_row(s).subject_sort=='created' else Subject.name
    return [dump(x) for x in s.scalars(select(Subject).order_by(order))]
@app.post('/api/v1/subjects',status_code=201)
def create_subject(data:SubjectIn,s:DBSession=Depends(db)): return save(s,Subject(**data.model_dump()))
@app.patch('/api/v1/subjects/{id}')
def patch_subject(id:str,data:SubjectPatch,s:DBSession=Depends(db)):
    o=get(s,Subject,id)
    for k,v in data.model_dump(exclude_unset=True).items(): setattr(o,k,v)
    return save(s,o)
@app.delete('/api/v1/subjects/{id}')
def delete_subject(id:str,s:DBSession=Depends(db)):
    o=get(s,Subject,id)
    if s.scalar(select(func.count()).select_from(Task).where(Task.subject_id==id)) or s.scalar(select(func.count()).select_from(StudySession).where(StudySession.subject_id==id)) or s.scalar(select(func.count()).select_from(ScheduleRule).where(ScheduleRule.subject_id==id)) or s.scalar(select(func.count()).select_from(Reminder).where(Reminder.subject_id==id)): fail('연결된 할 일이나 공부 기록·반복 규칙·복습 알림이 있어 삭제할 수 없습니다.',409)
    s.delete(o);s.commit();return {'ok':True}
@app.get('/api/v1/tasks')
def tasks(from_date:date|None=Query(None,alias='from'),to:date|None=None,status:str|None=None,subject_id:str|None=None,s:DBSession=Depends(db)):
    q=select(Task)
    if from_date:q=q.where(Task.scheduled_date>=from_date)
    if to:q=q.where(Task.scheduled_date<=to)
    if status:q=q.where(Task.status==status)
    if subject_id:q=q.where(Task.subject_id==subject_id)
    return [dump(x) for x in s.scalars(q.order_by(Task.scheduled_date,Task.created_at))]
@app.post('/api/v1/tasks',status_code=201)
def create_task(data:TaskIn,s:DBSession=Depends(db)):
    get(s,Subject,data.subject_id)
    o=Task(**data.model_dump());o.completed_at=now() if o.status=='done' else None
    return save(s,o)
@app.get('/api/v1/tasks/{id}')
def task(id:str,s:DBSession=Depends(db)): return dump(get(s,Task,id))
@app.patch('/api/v1/tasks/{id}')
def patch_task(id:str,data:TaskPatch,s:DBSession=Depends(db)):
    o=get(s,Task,id); values=data.model_dump(exclude_unset=True)
    if values.get('subject_id'):get(s,Subject,values['subject_id'])
    for k,v in values.items():setattr(o,k,v)
    if 'status' in values:o.completed_at=now() if o.status=='done' else None
    return save(s,o)
@app.delete('/api/v1/tasks/{id}')
def delete_task(id:str,s:DBSession=Depends(db)):
    o=get(s,Task,id)
    for session in s.scalars(select(StudySession).where(StudySession.task_id==id)):session.task_id=None
    for reminder in s.scalars(select(Reminder).where(Reminder.task_id==id)):reminder.task_id=None
    timer=s.get(Timer,1)
    if timer and timer.task_id==id:timer.task_id=None
    s.delete(o);s.commit();return {'ok':True}

@app.get('/api/v1/schedule-rules')
def schedule_rules(s:DBSession=Depends(db)):
    return [dump(x) for x in s.scalars(select(ScheduleRule).order_by(ScheduleRule.created_at))]

@app.post('/api/v1/schedule-rules',status_code=201)
def create_schedule_rule(data:ScheduleRuleIn,s:DBSession=Depends(db)):
    get(s,Subject,data.subject_id)
    if data.end_date<data.start_date or (data.end_date-data.start_date).days>365:fail('반복 기간은 시작일부터 최대 1년입니다.')
    existing=s.scalar(select(ScheduleRule).where(ScheduleRule.subject_id==data.subject_id,ScheduleRule.title==data.title,ScheduleRule.weekdays_mask==data.weekdays_mask,ScheduleRule.start_date==data.start_date,ScheduleRule.end_date==data.end_date))
    if existing:return {**dump(existing),'created_tasks':0}
    dates=[data.start_date+timedelta(days=offset) for offset in range((data.end_date-data.start_date).days+1)]
    dates=[day for day in dates if data.weekdays_mask & (1<<day.weekday())]
    if not dates:fail('선택한 기간에 해당하는 반복 요일이 없습니다.')
    rule=ScheduleRule(**data.model_dump())
    s.add(rule)
    try:s.flush()
    except IntegrityError:
        s.rollback()
        existing=s.scalar(select(ScheduleRule).where(ScheduleRule.subject_id==data.subject_id,ScheduleRule.title==data.title,ScheduleRule.weekdays_mask==data.weekdays_mask,ScheduleRule.start_date==data.start_date,ScheduleRule.end_date==data.end_date))
        if existing:return {**dump(existing),'created_tasks':0}
        fail('반복 규칙을 생성할 수 없습니다.',409)
    for day in dates:
        s.add(Task(subject_id=rule.subject_id,title=rule.title,description=rule.description,scheduled_date=day,occurrence_date=day,recurrence_rule_id=rule.id,estimated_minutes=rule.estimated_minutes,priority=rule.priority,status='todo'))
    s.commit();s.refresh(rule)
    return {**dump(rule),'created_tasks':len(dates)}

@app.delete('/api/v1/schedule-rules/{id}')
def delete_schedule_rule(id:str,s:DBSession=Depends(db)):
    rule=get(s,ScheduleRule,id)
    for task in s.scalars(select(Task).where(Task.recurrence_rule_id==id)):
        task.recurrence_rule_id=None
    s.delete(rule);s.commit();return {'ok':True}
def timer_view(t):
    if not t:return None
    x=dump(t);x.pop('intervals_json');x['elapsed_seconds']=t.accumulated_seconds
    return x
def sync_timer(s,t):
    if not t or t.mode!='pomodoro':return
    current=now()
    if t.state=='running':
        remaining=t.focus_minutes*60-(t.accumulated_seconds-t.cycle_start_seconds)
        deadline=t.running_since+timedelta(seconds=max(0,remaining))
        if current>=deadline:
            spans=json.loads(t.intervals_json)
            if deadline>t.running_since:
                spans.append([t.running_since.isoformat(),deadline.isoformat()])
            t.intervals_json=json.dumps(spans)
            t.accumulated_seconds=t.cycle_start_seconds+t.focus_minutes*60
            t.running_since=None
            t.cycles_completed+=1
            t.break_until=deadline+timedelta(minutes=t.break_minutes)
            t.state='break' if current<t.break_until else 'ready'
            s.commit()
    elif t.state=='break' and current>=t.break_until:
        t.state='ready';s.commit()
@app.get('/api/v1/timer')
def current_timer(s:DBSession=Depends(db)):
    t=s.get(Timer,1);sync_timer(s,t);return timer_view(t)
@app.post('/api/v1/timer/start')
def start_timer(data:TimerStart,s:DBSession=Depends(db)):
    get(s,Subject,data.subject_id)
    if data.task_id and get(s,Task,data.task_id).subject_id!=data.subject_id:fail('할 일의 과목이 다릅니다.')
    if s.get(Timer,1):fail('진행 중인 타이머가 있습니다.',409)
    started=now()
    t=Timer(id=1,subject_id=data.subject_id,task_id=data.task_id,state='running',started_at=started,running_since=started,accumulated_seconds=0,intervals_json='[]',mode=data.mode,focus_minutes=data.focus_minutes if data.mode=='pomodoro' else None,break_minutes=data.break_minutes if data.mode=='pomodoro' else None,cycle_start_seconds=0,cycles_completed=0)
    s.add(t);s.commit();return timer_view(t)
@app.post('/api/v1/timer/pause')
def pause_timer(s:DBSession=Depends(db)):
    t=s.get(Timer,1)
    sync_timer(s,t)
    if not t or t.state!='running':fail('일시정지할 타이머가 없습니다.',409)
    end=now(); spans=json.loads(t.intervals_json);spans.append([t.running_since.isoformat(),end.isoformat()]);t.intervals_json=json.dumps(spans);t.accumulated_seconds+=max(0,int((end-t.running_since).total_seconds()));t.running_since=None;t.state='paused';s.commit();return timer_view(t)
@app.post('/api/v1/timer/resume')
def resume_timer(s:DBSession=Depends(db)):
    t=s.get(Timer,1)
    sync_timer(s,t)
    if not t or t.state!='paused':fail('재개할 타이머가 없습니다.',409)
    t.running_since=now();t.state='running';s.commit();return timer_view(t)
@app.post('/api/v1/timer/next')
def next_pomodoro(s:DBSession=Depends(db)):
    t=s.get(Timer,1);sync_timer(s,t)
    if not t or t.mode!='pomodoro' or t.state!='ready':fail('휴식이 끝난 뒤 다음 집중을 시작할 수 있습니다.',409)
    t.cycle_start_seconds=t.accumulated_seconds
    t.running_since=now();t.break_until=None;t.state='running'
    s.commit();return timer_view(t)
@app.post('/api/v1/timer/finish')
def finish_timer(data:TimerFinish,s:DBSession=Depends(db)):
    existing=s.get(FinishKey,data.key)
    if existing:return dump(get(s,StudySession,existing.session_id))
    t=s.get(Timer,1)
    if not t:fail('종료할 타이머가 없습니다.',409)
    sync_timer(s,t)
    end=now();spans=json.loads(t.intervals_json)
    if t.state=='running':spans.append([t.running_since.isoformat(),end.isoformat()])
    focused=sum(max(0,int((datetime.fromisoformat(b)-datetime.fromisoformat(a)).total_seconds())) for a,b in spans)
    if focused<1:fail('1초 이상 집중한 뒤 저장하세요.')
    o=StudySession(subject_id=t.subject_id,task_id=t.task_id,started_at=t.started_at,ended_at=end,focused_seconds=focused,focus_rating=data.focus_rating,note=data.note,source='timer')
    s.add(o);s.flush()
    for a,b in spans:s.add(Interval(session_id=o.id,started_at=datetime.fromisoformat(a),ended_at=datetime.fromisoformat(b)))
    s.add(FinishKey(key=data.key,session_id=o.id));s.delete(t);s.commit();return dump(o)
@app.get('/api/v1/sessions')
def sessions(from_date:date|None=Query(None,alias='from'),to:date|None=None,subject_id:str|None=None,s:DBSession=Depends(db)):
    q=select(StudySession)
    if from_date:q=q.where(StudySession.ended_at>=datetime.combine(from_date,datetime.min.time(),KST).astimezone(timezone.utc))
    if to:q=q.where(StudySession.started_at<datetime.combine(to+timedelta(days=1),datetime.min.time(),KST).astimezone(timezone.utc))
    if subject_id:q=q.where(StudySession.subject_id==subject_id)
    return [dump(x) for x in s.scalars(q.order_by(StudySession.started_at.desc()))]
@app.post('/api/v1/sessions/manual',status_code=201)
def manual(data:Manual,s:DBSession=Depends(db)):
    get(s,Subject,data.subject_id)
    if data.task_id and get(s,Task,data.task_id).subject_id!=data.subject_id:fail('할 일의 과목이 다릅니다.')
    a=data.started_at;b=data.ended_at
    if not a.tzinfo or not b.tzinfo or b<=a or (b-a)>timedelta(hours=24):fail('시작·종료 시각을 확인하세요.')
    if s.scalar(select(func.count()).select_from(Interval).where(Interval.started_at<b,Interval.ended_at>a)):fail('기존 공부 기록과 시간이 겹칩니다.',409)
    o=StudySession(**data.model_dump(exclude={'started_at','ended_at'}),started_at=a,ended_at=b,focused_seconds=int((b-a).total_seconds()),source='manual')
    s.add(o);s.flush();s.add(Interval(session_id=o.id,started_at=a,ended_at=b));s.commit();return dump(o)
@app.patch('/api/v1/sessions/{id}')
def patch_session(id:str,data:SessionPatch,s:DBSession=Depends(db)):
    o=get(s,StudySession,id)
    for k,v in data.model_dump(exclude_unset=True).items():setattr(o,k,v)
    return save(s,o)
@app.delete('/api/v1/sessions/{id}')
def delete_session(id:str,s:DBSession=Depends(db)):
    o=get(s,StudySession,id)
    s.query(Interval).filter(Interval.session_id==id).delete();s.query(FinishKey).filter(FinishKey.session_id==id).delete();s.delete(o);s.commit();return {'ok':True}
def settings_row(s):
    o=s.get(Settings,1)
    if not o:o=Settings(id=1);s.add(o);s.commit();s.refresh(o)
    return o
@app.get('/api/v1/settings')
def settings(s:DBSession=Depends(db)):return dump(settings_row(s))
@app.patch('/api/v1/settings')
def patch_settings(data:SettingsPatch,s:DBSession=Depends(db)):
    o=settings_row(s)
    for k,v in data.model_dump(exclude_unset=True).items():setattr(o,k,v)
    return save(s,o)

@app.get('/api/v1/reminders')
def reminders(due_before:date|None=None,include_inactive:bool=False,s:DBSession=Depends(db)):
    q=select(Reminder)
    if not include_inactive:q=q.where(Reminder.is_active.is_(True))
    if due_before:q=q.where(Reminder.due_date<=due_before)
    return [dump(x) for x in s.scalars(q.order_by(Reminder.due_date,Reminder.created_at))]

@app.post('/api/v1/reminders',status_code=201)
def create_reminder(data:ReminderIn,s:DBSession=Depends(db)):
    get(s,Subject,data.subject_id)
    if data.task_id and get(s,Task,data.task_id).subject_id!=data.subject_id:fail('할 일의 과목이 다릅니다.')
    return save(s,Reminder(**data.model_dump(),is_active=True,completed_count=0))

@app.patch('/api/v1/reminders/{id}')
def patch_reminder(id:str,data:ReminderPatch,s:DBSession=Depends(db)):
    reminder=get(s,Reminder,id)
    for k,v in data.model_dump(exclude_unset=True).items():
        if k in ('title','due_date') and v is None:fail('제목과 날짜를 입력하세요.')
        setattr(reminder,k,v)
    return save(s,reminder)

@app.post('/api/v1/reminders/{id}/complete')
def complete_reminder(id:str,data:ReminderComplete,s:DBSession=Depends(db)):
    reminder=s.scalar(select(Reminder).where(Reminder.id==id).with_for_update())
    if not reminder:fail('대상을 찾을 수 없습니다.',404)
    if not reminder.is_active or reminder.due_date!=data.expected_due_date:fail('알림 날짜가 변경됐습니다. 다시 조회하세요.',409)
    reminder.completed_count+=1
    reminder.last_completed_at=now()
    if reminder.repeat_days:
        reminder.due_date=max(reminder.due_date,datetime.now(KST).date())+timedelta(days=reminder.repeat_days)
    else:reminder.is_active=False
    return save(s,reminder)

@app.delete('/api/v1/reminders/{id}')
def delete_reminder(id:str,s:DBSession=Depends(db)):
    reminder=get(s,Reminder,id);s.delete(reminder);s.commit();return {'ok':True}
def summary(s,a,b):
    start=datetime.combine(a,datetime.min.time(),KST).astimezone(timezone.utc);end=datetime.combine(b+timedelta(days=1),datetime.min.time(),KST).astimezone(timezone.utc)
    daily=seconds_by_day(s,start,end);ts=list(s.scalars(select(Task).where(Task.scheduled_date>=a,Task.scheduled_date<=b)))
    per_subject={}
    for interval,subject_id in s.execute(select(Interval,StudySession.subject_id).join(StudySession,Interval.session_id==StudySession.id).where(Interval.ended_at>start,Interval.started_at<end)):
        per_subject[subject_id]=per_subject.get(subject_id,0)+max(0,(min(interval.ended_at,end)-max(interval.started_at,start)).total_seconds())
    return {'daily_seconds':daily,'total_seconds':round(sum(daily.values())),'planned_minutes':sum(t.estimated_minutes for t in ts),'completed_tasks':sum(t.status=='done' for t in ts),'total_tasks':len(ts),'by_subject':per_subject}
@app.get('/api/v1/analytics')
def analytics(from_date:date=Query(...,alias='from'),to:date=Query(...),s:DBSession=Depends(db)):
    if to<from_date or (to-from_date).days>366:fail('조회 기간을 확인하세요.')
    return summary(s,from_date,to)
@app.get('/api/v1/dashboard')
def dashboard(day:date=Query(default_factory=lambda:datetime.now(KST).date(),alias='date'),s:DBSession=Depends(db)):
    today=summary(s,day,day);week=summary(s,day-timedelta(days=day.weekday()),day+timedelta(days=6-day.weekday()))
    first=day-timedelta(days=366);daily=summary(s,first,day)['daily_seconds'];cursor=day if daily.get(day.isoformat(),0)>0 else day-timedelta(days=1);streak=0
    while daily.get(cursor.isoformat(),0)>0:streak+=1;cursor-=timedelta(days=1)
    return {**today,'week_seconds':week['total_seconds'],'streak':streak,'target_minutes':settings_row(s).daily_target_minutes,'tasks':[dump(x) for x in s.scalars(select(Task).where(Task.scheduled_date==day).order_by(Task.created_at))]}

def validate_reschedule(data):
    span=(data.end_date-data.base_date).days
    if span<1 or span>366:fail('재배치 기간은 기준일 다음 날부터 최대 366일입니다.')

@app.post('/api/v1/schedule/reschedule-preview')
def reschedule_preview(data:RescheduleIn,s:DBSession=Depends(db)):
    validate_reschedule(data)
    tasks=list(s.scalars(select(Task)))
    return {**plan_reschedule(tasks,data.base_date,data.end_date,data.daily_capacity_minutes,data.weekdays_mask),
        'snapshot':task_snapshot(tasks)}

@app.post('/api/v1/schedule/reschedule-apply')
def reschedule_apply(data:RescheduleApply,s:DBSession=Depends(db)):
    validate_reschedule(data)
    s.execute(text('LOCK TABLE study_tasks IN SHARE ROW EXCLUSIVE MODE'))
    tasks=list(s.scalars(select(Task).order_by(Task.id).with_for_update()))
    if task_snapshot(tasks)!=data.expected_snapshot:fail('계획이 변경됐습니다. 다시 미리보기를 실행하세요.',409)
    plan=plan_reschedule(tasks,data.base_date,data.end_date,data.daily_capacity_minutes,data.weekdays_mask)
    by_id={task.id:task for task in tasks}
    for move in plan['moves']:
        by_id[move['task_id']].scheduled_date=date.fromisoformat(move['to_date'])
    s.commit()
    return {'applied_count':len(plan['moves']),'unplaced':plan['unplaced']}

@app.get('/api/v1/reviews')
def reviews(from_date:date|None=Query(None,alias='from'),to:date|None=None,s:DBSession=Depends(db)):
    q=select(Review)
    if from_date:q=q.where(Review.review_date>=from_date)
    if to:q=q.where(Review.review_date<=to)
    return [dump(review) for review in s.scalars(q.order_by(Review.review_date.desc()))]

@app.post('/api/v1/reviews',status_code=201)
def create_review(data:ReviewIn,s:DBSession=Depends(db)):
    if data.review_date.weekday()!=0:fail('회고 날짜는 주 시작일인 월요일이어야 합니다.')
    if not data.content.strip():fail('회고 내용을 입력하세요.')
    return save(s,Review(review_date=data.review_date,content=data.content.strip()))

@app.patch('/api/v1/reviews/{id}')
def patch_review(id:str,data:ReviewPatch,s:DBSession=Depends(db)):
    if not data.content.strip():fail('회고 내용을 입력하세요.')
    review=get(s,Review,id);review.content=data.content.strip()
    return save(s,review)

@app.delete('/api/v1/reviews/{id}')
def delete_review(id:str,s:DBSession=Depends(db)):
    review=get(s,Review,id);s.delete(review);s.commit();return {'ok':True}

BACKUP_MODELS={'subjects':Subject,'tasks':Task,'sessions':StudySession,'intervals':Interval,
    'goals':Goal,'milestones':Milestone,'schedule_rules':ScheduleRule,'reviews':Review,'reminders':Reminder}

def current_backup_data(s):
    data={name:[dump(row) for row in s.scalars(select(model).order_by(model.id))]
        for name,model in BACKUP_MODELS.items()}
    settings=s.get(Settings,1)
    data['settings']=dump(settings) if settings else None
    return data

def checked_backup(raw):
    if len(json.dumps(raw,ensure_ascii=False).encode('utf-8'))>10*1024*1024:fail('백업 파일은 10MB 이하여야 합니다.')
    try:return parse_backup(raw)
    except ValueError as error:fail(str(error))

def backup_row_data(row):
    return {key:str(value) if isinstance(value,uuid.UUID) else value
        for key,value in row.model_dump().items()}

@app.post('/api/v1/import/preview')
def import_preview(data:ImportPreview,s:DBSession=Depends(db)):
    backup=checked_backup(data.backup)
    if s.get(Timer,1):fail('활성 타이머를 종료한 뒤 복원하세요.',409)
    current=current_backup_data(s)
    return {'policy':'replace_all','backup_counts':counts(backup),'current_counts':counts(current),
        'backup_digest':digest(backup.model_dump(mode='json')),
        'current_digest':digest(current),'exported_at':backup.exported_at}

@app.post('/api/v1/import/apply')
def import_apply(data:ImportApply,s:DBSession=Depends(db)):
    backup=checked_backup(data.backup)
    if digest(backup.model_dump(mode='json'))!=data.expected_backup_digest:fail('백업 파일이 변경됐습니다. 다시 미리보기를 실행하세요.',409)
    s.execute(text('LOCK TABLE subjects, study_tasks, study_sessions, session_intervals, active_timer, user_settings, goals, milestones, schedule_rules, reviews, review_reminders, finish_keys IN ACCESS EXCLUSIVE MODE'))
    if s.get(Timer,1):fail('활성 타이머를 종료한 뒤 복원하세요.',409)
    if digest(current_backup_data(s))!=data.expected_current_digest:fail('현재 데이터가 변경됐습니다. 다시 미리보기를 실행하세요.',409)
    try:
        for model in (FinishKey,Interval,StudySession,Reminder,Task,ScheduleRule,Milestone,Goal,Review,Settings,Subject):
            s.execute(delete(model))
        for name in ('subjects','goals','schedule_rules','settings','reviews','tasks','milestones','sessions','intervals','reminders'):
            rows=[getattr(backup,name)] if name=='settings' else getattr(backup,name)
            model=Settings if name=='settings' else BACKUP_MODELS[name]
            s.add_all(model(**backup_row_data(row)) for row in rows)
            s.flush()
        s.commit()
    except IntegrityError:
        s.rollback();fail('백업 데이터의 중복 또는 연결 제약으로 복원하지 못했습니다.',409)
    return {'restored_counts':counts(backup)}

def current_csv_state(s):
    subjects=list(s.scalars(select(Subject).order_by(Subject.id)))
    tasks=list(s.scalars(select(Task).order_by(Task.id)))
    snapshot=digest({'subjects':[dump(x) for x in subjects],'tasks':[dump(x) for x in tasks]})
    return subjects,tasks,snapshot

@app.get('/api/v1/export/tasks.csv')
def export_tasks_csv(s:DBSession=Depends(db)):
    subjects,tasks,_=current_csv_state(s)
    return Response(write_tasks_csv(tasks,subjects),media_type='text/csv; charset=utf-8',
        headers={'Content-Disposition':'attachment; filename="studyflow-tasks.csv"'})

@app.post('/api/v1/import/tasks-csv/preview')
def import_tasks_csv_preview(data:CsvImportPreview,s:DBSession=Depends(db)):
    subjects,tasks,snapshot=current_csv_state(s)
    try:rows,skipped=parse_tasks_csv(data.csv_text,subjects,tasks)
    except ValueError as error:fail(str(error))
    return {'importable':rows,'skipped':skipped,'current_digest':snapshot,'csv_digest':csv_digest(data.csv_text)}

@app.post('/api/v1/import/tasks-csv/apply')
def import_tasks_csv_apply(data:CsvImportApply,s:DBSession=Depends(db)):
    if csv_digest(data.csv_text)!=data.expected_csv_digest:fail('CSV 파일이 변경됐습니다. 다시 미리보기를 실행하세요.',409)
    s.execute(text('LOCK TABLE subjects, study_tasks IN SHARE ROW EXCLUSIVE MODE'))
    subjects,tasks,snapshot=current_csv_state(s)
    if snapshot!=data.expected_current_digest:fail('현재 계획이 변경됐습니다. 다시 미리보기를 실행하세요.',409)
    try:rows,skipped=parse_tasks_csv(data.csv_text,subjects,tasks)
    except ValueError as error:fail(str(error))
    for row in rows:
        values={key:value for key,value in row.items() if key!='row'}
        task=Task(**values)
        if task.status=='done':task.completed_at=now()
        s.add(task)
    s.commit()
    return {'created_count':len(rows),'skipped_count':len(skipped)}

@app.get('/api/v1/export')
def export(s:DBSession=Depends(db)):
    settings_row(s)
    return {'schema_version':5,'exported_at':now(),**current_backup_data(s)}

def goal_view(s,o):
    return {**dump(o),'milestones':[dump(m) for m in s.scalars(select(Milestone).where(Milestone.goal_id==o.id).order_by(Milestone.sort_order,Milestone.id))]}

@app.get('/api/v1/goals')
def goals(s:DBSession=Depends(db)):
    return [goal_view(s,o) for o in s.scalars(select(Goal).order_by(Goal.target_date,Goal.created_at))]

@app.post('/api/v1/goals',status_code=201)
def create_goal(data:GoalIn,s:DBSession=Depends(db)):
    if data.target_date<data.start_date:fail('목표 종료일은 시작일보다 빠를 수 없습니다.')
    o=Goal(**data.model_dump());save(s,o);return goal_view(s,o)

@app.get('/api/v1/goals/{id}')
def read_goal(id:str,s:DBSession=Depends(db)):return goal_view(s,get(s,Goal,id))

@app.patch('/api/v1/goals/{id}')
def patch_goal(id:str,data:GoalPatch,s:DBSession=Depends(db)):
    o=get(s,Goal,id)
    for k,v in data.model_dump(exclude_unset=True).items():setattr(o,k,v)
    if o.target_date<o.start_date:fail('목표 종료일은 시작일보다 빠를 수 없습니다.')
    save(s,o);return goal_view(s,o)

@app.delete('/api/v1/goals/{id}')
def delete_goal(id:str,s:DBSession=Depends(db)):
    o=get(s,Goal,id)
    s.query(Milestone).filter(Milestone.goal_id==id).delete()
    s.delete(o);s.commit();return {'ok':True}

@app.post('/api/v1/goals/{id}/milestones',status_code=201)
def create_milestone(id:str,data:MilestoneIn,s:DBSession=Depends(db)):
    get(s,Goal,id)
    return save(s,Milestone(goal_id=id,**data.model_dump()))

@app.patch('/api/v1/goals/{id}/milestones/{mid}')
def patch_milestone(id:str,mid:str,data:MilestonePatch,s:DBSession=Depends(db)):
    o=get(s,Milestone,mid)
    if o.goal_id!=id:fail('대상을 찾을 수 없습니다.',404)
    for k,v in data.model_dump(exclude_unset=True).items():setattr(o,k,v)
    if 'is_completed' in data.model_fields_set:o.completed_at=now() if o.is_completed else None
    return save(s,o)

@app.delete('/api/v1/goals/{id}/milestones/{mid}')
def delete_milestone(id:str,mid:str,s:DBSession=Depends(db)):
    o=get(s,Milestone,mid)
    if o.goal_id!=id:fail('대상을 찾을 수 없습니다.',404)
    s.delete(o);s.commit();return {'ok':True}
