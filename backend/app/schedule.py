import hashlib
import json
from datetime import timedelta

PRIORITY={'high':0,'medium':1,'low':2}

def task_snapshot(tasks):
    rows=[{
        'id':t.id,'title':t.title,'scheduled_date':t.scheduled_date.isoformat(),
        'estimated_minutes':t.estimated_minutes,'priority':t.priority,'status':t.status,
        'subject_id':t.subject_id,'updated_at':t.updated_at.isoformat()
    } for t in sorted(tasks,key=lambda item:item.id)]
    return hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def plan_reschedule(tasks,base_date,end_date,daily_capacity_minutes,weekdays_mask):
    dates=[base_date+timedelta(days=i) for i in range(1,(end_date-base_date).days+1)]
    dates=[day for day in dates if weekdays_mask & (1<<day.weekday())]
    reserved={day:0 for day in dates}
    for task in tasks:
        if task.status!='done' and task.scheduled_date in reserved:
            reserved[task.scheduled_date]+=task.estimated_minutes
    candidates=sorted(
        (task for task in tasks if task.status!='done' and task.scheduled_date<=base_date),
        key=lambda task:(PRIORITY.get(task.priority,1),task.scheduled_date,task.created_at,task.id))
    moves=[];unplaced=[]
    for task in candidates:
        destination=next((day for day in dates if daily_capacity_minutes-reserved[day]>=task.estimated_minutes),None)
        item={'task_id':task.id,'title':task.title,'from_date':task.scheduled_date.isoformat(),'estimated_minutes':task.estimated_minutes}
        if destination is None:
            unplaced.append({**item,'reason':'선택한 기간에 충분한 빈 시간이 없습니다.'})
            continue
        reserved[destination]+=task.estimated_minutes
        moves.append({**item,'to_date':destination.isoformat()})
    return {'moves':moves,'unplaced':unplaced,'unplaced_minutes':sum(item['estimated_minutes'] for item in unplaced),
        'daily_load':[{'date':day.isoformat(),'planned_minutes':reserved[day],'capacity_minutes':daily_capacity_minutes} for day in dates]}
