from datetime import datetime, timezone
from types import SimpleNamespace
from app.main import local_day, seconds_by_day
from app import main
import json

def test_seoul_midnight():
    assert str(local_day(datetime(2026,11,17,15,0,tzinfo=timezone.utc))) == '2026-11-18'

def test_interval_split_at_seoul_midnight():
    interval=SimpleNamespace(started_at=datetime(2026,11,17,14,59,tzinfo=timezone.utc),ended_at=datetime(2026,11,17,15,1,tzinfo=timezone.utc))
    class FakeSession:
        def scalars(self,query): return [interval]
    totals=seconds_by_day(FakeSession(),datetime(2026,11,17,0,0,tzinfo=timezone.utc),datetime(2026,11,18,0,0,tzinfo=timezone.utc))
    assert totals=={'2026-11-17':60,'2026-11-18':60}

def test_pomodoro_caps_focus_and_excludes_break(monkeypatch):
    start=datetime(2026,12,20,0,0,tzinfo=timezone.utc)
    monkeypatch.setattr(main,'now',lambda:start.replace(minute=30))
    timer=SimpleNamespace(mode='pomodoro',state='running',focus_minutes=25,break_minutes=5,
        running_since=start,accumulated_seconds=0,cycle_start_seconds=0,
        intervals_json='[]',cycles_completed=0,break_until=None)
    class FakeSession:
        commits=0
        def commit(self): self.commits+=1
    session=FakeSession()
    main.sync_timer(session,timer)
    assert timer.state=='ready'
    assert timer.accumulated_seconds==25*60
    assert timer.cycles_completed==1
    assert len(json.loads(timer.intervals_json))==1
    assert session.commits==1
