from datetime import date
from types import SimpleNamespace
import pytest
from app.csv_transfer import write_tasks_csv, parse_tasks_csv


def test_csv_roundtrip_and_duplicate_skip():
    subject=SimpleNamespace(id='subject',name='네트워크')
    task=SimpleNamespace(id='task',subject_id='subject',title='OSPF 공부',scheduled_date=date(2026,12,20),
        estimated_minutes=45,priority='high',status='todo',description='라우팅')
    content=write_tasks_csv([task],[subject])
    rows,skipped=parse_tasks_csv(content,[subject],[])
    assert len(rows)==1 and rows[0]['title']=='OSPF 공부' and not skipped
    rows,skipped=parse_tasks_csv(content,[subject],[task])
    assert not rows and len(skipped)==1


def test_csv_rejects_unknown_subject():
    content='subject,title,scheduled_date,estimated_minutes,priority,status,description\r\n없는 과목,복습,2026-12-20,30,medium,todo,\r\n'
    with pytest.raises(ValueError,match='과목이 없습니다'):
        parse_tasks_csv(content,[],[])


def test_csv_escapes_spreadsheet_formula():
    subject=SimpleNamespace(id='subject',name='테스트')
    task=SimpleNamespace(id='task',subject_id='subject',title='=1+1',scheduled_date=date(2026,12,20),
        estimated_minutes=30,priority='medium',status='todo',description='@value')
    content=write_tasks_csv([task],[subject])
    assert "'=1+1" in content
    rows,_=parse_tasks_csv(content,[subject],[])
    assert rows[0]['title']=='=1+1' and rows[0]['description']=='@value'
