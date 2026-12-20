from datetime import datetime, timezone
from uuid import uuid4
import pytest
from app.backup import parse_backup


def empty_v4():
    stamp=datetime(2026,12,20,tzinfo=timezone.utc).isoformat()
    return {'schema_version':4,'exported_at':stamp,'subjects':[],'tasks':[],
        'sessions':[],'intervals':[],'settings':{'id':1,'daily_target_minutes':180,
        'theme':'system','subject_sort':'name','updated_at':stamp},'goals':[],
        'milestones':[],'schedule_rules':[],'reviews':[]}


def test_older_backup_adds_new_fields():
    backup=parse_backup(empty_v4())
    assert backup.schema_version==5
    assert backup.reminders==[]
    assert backup.settings.browser_reminders_enabled is False


def test_version_one_backup_adds_later_collections():
    data=empty_v4();data['schema_version']=1
    for name in ('goals','milestones','schedule_rules','reviews'):data.pop(name)
    backup=parse_backup(data)
    assert backup.goals==[] and backup.schedule_rules==[] and backup.reviews==[] and backup.reminders==[]


def test_backup_rejects_missing_subject_reference():
    data=empty_v4()
    stamp=data['exported_at']
    data['tasks']=[{'id':str(uuid4()),'subject_id':str(uuid4()),'title':'고아 작업',
        'recurrence_rule_id':None,'occurrence_date':None,
        'description':None,'scheduled_date':'2026-12-20','estimated_minutes':30,
        'priority':'medium','status':'todo','completed_at':None,'created_at':stamp,
        'updated_at':stamp}]
    with pytest.raises(ValueError,match='연결 데이터'):
        parse_backup(data)


def test_backup_rejects_unsupported_schema():
    data=empty_v4();data['schema_version']=99
    with pytest.raises(ValueError,match='스키마 버전'):
        parse_backup(data)
