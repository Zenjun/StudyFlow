from datetime import date, datetime, timezone
from types import SimpleNamespace
from app.schedule import plan_reschedule, task_snapshot

def task(id,day,minutes,priority='medium',status='todo'):
    return SimpleNamespace(id=id,title=id,scheduled_date=date.fromisoformat(day),estimated_minutes=minutes,
        priority=priority,status=status,subject_id='subject',created_at=datetime(2026,1,1,tzinfo=timezone.utc),
        updated_at=datetime(2026,1,1,tzinfo=timezone.utc))

def test_reschedule_keeps_whole_tasks_and_respects_existing_load():
    tasks=[task('existing','2026-12-22',60),task('large','2026-12-20',120),task('small','2026-12-20',60,'high')]
    result=plan_reschedule(tasks,date(2026,12,21),date(2026,12,23),120,127)
    assert [(m['task_id'],m['to_date']) for m in result['moves']]==[('small','2026-12-22'),('large','2026-12-23')]
    assert result['unplaced']==[]

def test_reschedule_reports_unplaced_without_splitting():
    tasks=[task('existing','2026-12-22',60),task('large','2026-12-20',120)]
    result=plan_reschedule(tasks,date(2026,12,21),date(2026,12,23),60,127)
    assert result['moves']==[]
    assert result['unplaced_minutes']==120
    assert result['unplaced'][0]['task_id']=='large'

def test_snapshot_changes_when_plan_changes():
    tasks=[task('one','2026-12-20',60)]
    before=task_snapshot(tasks)
    tasks[0].estimated_minutes=90
    assert task_snapshot(tasks)!=before
