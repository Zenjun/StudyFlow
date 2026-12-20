import hashlib
import json
from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError


class Row(BaseModel):
    model_config=ConfigDict(extra='forbid')


class SubjectRow(Row):
    id:UUID
    name:str=Field(min_length=1,max_length=80)
    color:str=Field(pattern=r'^#[0-9a-fA-F]{6}$')
    description:str|None
    created_at:AwareDatetime
    updated_at:AwareDatetime


class TaskRow(Row):
    id:UUID
    subject_id:UUID
    recurrence_rule_id:UUID|None
    occurrence_date:date|None
    title:str=Field(min_length=1,max_length=160)
    description:str|None
    scheduled_date:date
    estimated_minutes:int=Field(ge=1,le=1440)
    priority:Literal['low','medium','high']
    status:Literal['todo','in_progress','done']
    completed_at:AwareDatetime|None
    created_at:AwareDatetime
    updated_at:AwareDatetime


class SessionRow(Row):
    id:UUID
    subject_id:UUID
    task_id:UUID|None
    started_at:AwareDatetime
    ended_at:AwareDatetime
    focused_seconds:int=Field(ge=0)
    focus_rating:int|None=Field(ge=1,le=5)
    note:str|None
    source:Literal['timer','manual']
    created_at:AwareDatetime


class IntervalRow(Row):
    id:UUID
    session_id:UUID
    started_at:AwareDatetime
    ended_at:AwareDatetime


class SettingsRow(Row):
    id:Literal[1]
    daily_target_minutes:int=Field(ge=1,le=1440)
    theme:Literal['light','dark','system']
    subject_sort:Literal['name','created']
    browser_reminders_enabled:bool
    updated_at:AwareDatetime


class GoalRow(Row):
    id:UUID
    title:str=Field(min_length=1,max_length=160)
    description:str|None
    start_date:date
    target_date:date
    status:Literal['active','completed','paused']
    created_at:AwareDatetime
    updated_at:AwareDatetime


class MilestoneRow(Row):
    id:UUID
    goal_id:UUID
    title:str=Field(min_length=1,max_length=160)
    sort_order:int
    is_completed:bool
    completed_at:AwareDatetime|None


class ScheduleRuleRow(Row):
    id:UUID
    subject_id:UUID
    title:str=Field(min_length=1,max_length=160)
    description:str|None
    estimated_minutes:int=Field(ge=1,le=1440)
    priority:Literal['low','medium','high']
    weekdays_mask:int=Field(ge=1,le=127)
    start_date:date
    end_date:date
    created_at:AwareDatetime


class ReviewRow(Row):
    id:UUID
    review_date:date
    content:str=Field(min_length=1,max_length=5000)
    created_at:AwareDatetime
    updated_at:AwareDatetime


class ReminderRow(Row):
    id:UUID
    subject_id:UUID
    task_id:UUID|None
    title:str=Field(min_length=1,max_length=160)
    due_date:date
    repeat_days:int|None=Field(ge=1,le=365)
    is_active:bool
    completed_count:int=Field(ge=0)
    last_completed_at:AwareDatetime|None
    created_at:AwareDatetime
    updated_at:AwareDatetime


class Backup(Row):
    schema_version:Literal[5]
    exported_at:AwareDatetime
    subjects:list[SubjectRow]
    tasks:list[TaskRow]
    sessions:list[SessionRow]
    intervals:list[IntervalRow]
    settings:SettingsRow
    goals:list[GoalRow]
    milestones:list[MilestoneRow]
    schedule_rules:list[ScheduleRuleRow]
    reviews:list[ReviewRow]
    reminders:list[ReminderRow]


COLLECTIONS=('subjects','tasks','sessions','intervals','goals','milestones','schedule_rules','reviews','reminders')


def parse_backup(raw):
    if not isinstance(raw,dict):raise ValueError('백업 형식이 올바르지 않습니다.')
    version=raw.get('schema_version')
    if type(version) is not int or version not in (1,2,3,4,5):raise ValueError('지원하지 않는 백업 스키마 버전입니다.')
    data=dict(raw)
    data['schema_version']=5
    if version<2:
        data.setdefault('goals',[]);data.setdefault('milestones',[])
    if version<3:
        data.setdefault('schedule_rules',[])
        if not isinstance(data.get('tasks'),list) or any(not isinstance(item,dict) for item in data['tasks']):raise ValueError('할 일 목록 형식이 올바르지 않습니다.')
        data['tasks']=[{'recurrence_rule_id':None,'occurrence_date':None,**item} for item in data['tasks']]
    if version<4:data.setdefault('reviews',[])
    if version<5:
        data.setdefault('reminders',[])
        if isinstance(data.get('settings'),dict):data['settings']={'browser_reminders_enabled':False,**data['settings']}
    try:backup=Backup.model_validate(data)
    except ValidationError as error:raise ValueError(f'백업 스키마 검증 실패: {error.error_count()}개 필드') from error
    ids={name:{row.id for row in getattr(backup,name)} for name in COLLECTIONS}
    for name in COLLECTIONS:
        if len(ids[name])!=len(getattr(backup,name)):raise ValueError(f'{name}에 중복 ID가 있습니다.')
    if len({s.name for s in backup.subjects})!=len(backup.subjects):raise ValueError('과목 이름이 중복됩니다.')
    if len({r.review_date for r in backup.reviews})!=len(backup.reviews):raise ValueError('회고 날짜가 중복됩니다.')
    if any(r.review_date.weekday()!=0 for r in backup.reviews):raise ValueError('회고 날짜는 월요일이어야 합니다.')
    if any(g.target_date<g.start_date for g in backup.goals):raise ValueError('목표 날짜가 올바르지 않습니다.')
    if any(r.end_date<r.start_date for r in backup.schedule_rules):raise ValueError('반복 규칙 날짜가 올바르지 않습니다.')
    if any(t.subject_id not in ids['subjects'] or (t.recurrence_rule_id and t.recurrence_rule_id not in ids['schedule_rules']) for t in backup.tasks):raise ValueError('할 일의 연결 데이터가 없습니다.')
    if any(s.subject_id not in ids['subjects'] or (s.task_id and s.task_id not in ids['tasks']) or s.ended_at<s.started_at for s in backup.sessions):raise ValueError('공부 기록의 연결 데이터나 시간이 올바르지 않습니다.')
    if any(i.session_id not in ids['sessions'] or i.ended_at<i.started_at for i in backup.intervals):raise ValueError('집중 구간의 연결 데이터나 시간이 올바르지 않습니다.')
    if any(m.goal_id not in ids['goals'] for m in backup.milestones):raise ValueError('마일스톤의 목표가 없습니다.')
    if any(r.subject_id not in ids['subjects'] for r in backup.schedule_rules):raise ValueError('반복 규칙의 과목이 없습니다.')
    if any(r.subject_id not in ids['subjects'] or (r.task_id and r.task_id not in ids['tasks']) for r in backup.reminders):raise ValueError('복습 알림의 연결 데이터가 없습니다.')
    rule_subject={r.id:r.subject_id for r in backup.schedule_rules}
    if any(t.recurrence_rule_id and rule_subject[t.recurrence_rule_id]!=t.subject_id for t in backup.tasks):raise ValueError('반복 할 일의 과목이 다릅니다.')
    if any(t.recurrence_rule_id and not t.occurrence_date for t in backup.tasks):raise ValueError('반복 할 일의 발생일이 없습니다.')
    recurrence_keys=[(t.recurrence_rule_id,t.occurrence_date) for t in backup.tasks if t.recurrence_rule_id]
    if len(set(recurrence_keys))!=len(recurrence_keys):raise ValueError('반복 할 일 발생일이 중복됩니다.')
    rule_keys=[(r.subject_id,r.title,r.weekdays_mask,r.start_date,r.end_date) for r in backup.schedule_rules]
    if len(set(rule_keys))!=len(rule_keys):raise ValueError('반복 규칙이 중복됩니다.')
    task_subject={t.id:t.subject_id for t in backup.tasks}
    if any(r.task_id and task_subject[r.task_id]!=r.subject_id for r in backup.reminders):raise ValueError('복습 알림의 과목이 다릅니다.')
    return backup


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),default=str).encode()).hexdigest()


def counts(value):
    return {name:len(value[name] if isinstance(value,dict) else getattr(value,name)) for name in COLLECTIONS}
