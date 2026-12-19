from datetime import datetime, timezone
from types import SimpleNamespace
from app.main import local_day, seconds_by_day

def test_seoul_midnight():
    assert str(local_day(datetime(2026,11,17,15,0,tzinfo=timezone.utc))) == '2026-11-18'

def test_interval_split_at_seoul_midnight():
    interval=SimpleNamespace(started_at=datetime(2026,11,17,14,59,tzinfo=timezone.utc),ended_at=datetime(2026,11,17,15,1,tzinfo=timezone.utc))
    class FakeSession:
        def scalars(self,query): return [interval]
    totals=seconds_by_day(FakeSession(),datetime(2026,11,17,0,0,tzinfo=timezone.utc),datetime(2026,11,18,0,0,tzinfo=timezone.utc))
    assert totals=={'2026-11-17':60,'2026-11-18':60}
