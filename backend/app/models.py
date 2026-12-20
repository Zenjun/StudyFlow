import uuid
from datetime import date, datetime, timezone
from sqlalchemy import String, Integer, Date, DateTime, ForeignKey, Text, CheckConstraint, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base

def uid(): return str(uuid.uuid4())
def now(): return datetime.now(timezone.utc)
class Subject(Base):
    __tablename__='subjects'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    name: Mapped[str]=mapped_column(String(80),unique=True)
    color: Mapped[str]=mapped_column(String(7),default='#5b69d6')
    description: Mapped[str|None]=mapped_column(Text)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,onupdate=now)
class Task(Base):
    __tablename__='study_tasks'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    subject_id: Mapped[str]=mapped_column(ForeignKey('subjects.id'))
    recurrence_rule_id: Mapped[str|None]=mapped_column(ForeignKey('schedule_rules.id',ondelete='SET NULL'))
    occurrence_date: Mapped[date|None]=mapped_column(Date)
    title: Mapped[str]=mapped_column(String(160))
    description: Mapped[str|None]=mapped_column(Text)
    scheduled_date: Mapped[datetime]=mapped_column(Date,index=True)
    estimated_minutes: Mapped[int]=mapped_column(Integer)
    priority: Mapped[str]=mapped_column(String(10),default='medium')
    status: Mapped[str]=mapped_column(String(20),default='todo')
    completed_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,onupdate=now)
    __table_args__=(CheckConstraint('estimated_minutes between 1 and 1440'),UniqueConstraint('recurrence_rule_id','occurrence_date',name='uq_rule_occurrence'))
class StudySession(Base):
    __tablename__='study_sessions'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    subject_id: Mapped[str]=mapped_column(ForeignKey('subjects.id'))
    task_id: Mapped[str|None]=mapped_column(ForeignKey('study_tasks.id',ondelete='SET NULL'))
    started_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    focused_seconds: Mapped[int]=mapped_column(Integer)
    focus_rating: Mapped[int|None]=mapped_column(Integer)
    note: Mapped[str|None]=mapped_column(Text)
    source: Mapped[str]=mapped_column(String(20))
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
class Interval(Base):
    __tablename__='session_intervals'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    session_id: Mapped[str]=mapped_column(ForeignKey('study_sessions.id',ondelete='CASCADE'),index=True)
    started_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
class Timer(Base):
    __tablename__='active_timer'
    id: Mapped[int]=mapped_column(Integer,primary_key=True,default=1)
    subject_id: Mapped[str]=mapped_column(ForeignKey('subjects.id'))
    task_id: Mapped[str|None]=mapped_column(ForeignKey('study_tasks.id',ondelete='SET NULL'))
    state: Mapped[str]=mapped_column(String(10))
    started_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    running_since: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    accumulated_seconds: Mapped[int]=mapped_column(Integer,default=0)
    intervals_json: Mapped[str]=mapped_column(Text,default='[]')
    mode: Mapped[str]=mapped_column(String(12),default='stopwatch')
    focus_minutes: Mapped[int|None]=mapped_column(Integer)
    break_minutes: Mapped[int|None]=mapped_column(Integer)
    cycle_start_seconds: Mapped[int]=mapped_column(Integer,default=0)
    cycles_completed: Mapped[int]=mapped_column(Integer,default=0)
    break_until: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
class Settings(Base):
    __tablename__='user_settings'
    id: Mapped[int]=mapped_column(Integer,primary_key=True,default=1)
    daily_target_minutes: Mapped[int]=mapped_column(Integer,default=180)
    theme: Mapped[str]=mapped_column(String(10),default='system')
    subject_sort: Mapped[str]=mapped_column(String(10),default='name')
    browser_reminders_enabled: Mapped[bool]=mapped_column(default=False)
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,onupdate=now)
class FinishKey(Base):
    __tablename__='finish_keys'
    key: Mapped[str]=mapped_column(String(100),primary_key=True)
    session_id: Mapped[str]=mapped_column(ForeignKey('study_sessions.id'))

class Goal(Base):
    __tablename__='goals'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    title: Mapped[str]=mapped_column(String(160))
    description: Mapped[str|None]=mapped_column(Text)
    start_date: Mapped[datetime]=mapped_column(Date)
    target_date: Mapped[datetime]=mapped_column(Date)
    status: Mapped[str]=mapped_column(String(20),default='active')
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,onupdate=now)
    __table_args__=(CheckConstraint('target_date >= start_date',name='goal_dates_valid'),)

class Milestone(Base):
    __tablename__='milestones'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    goal_id: Mapped[str]=mapped_column(ForeignKey('goals.id',ondelete='CASCADE'),index=True)
    title: Mapped[str]=mapped_column(String(160))
    sort_order: Mapped[int]=mapped_column(Integer,default=0)
    is_completed: Mapped[bool]=mapped_column(default=False)
    completed_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))

class ScheduleRule(Base):
    __tablename__='schedule_rules'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    subject_id: Mapped[str]=mapped_column(ForeignKey('subjects.id'))
    title: Mapped[str]=mapped_column(String(160))
    description: Mapped[str|None]=mapped_column(Text)
    estimated_minutes: Mapped[int]=mapped_column(Integer)
    priority: Mapped[str]=mapped_column(String(10),default='medium')
    weekdays_mask: Mapped[int]=mapped_column(Integer)
    start_date: Mapped[date]=mapped_column(Date)
    end_date: Mapped[date]=mapped_column(Date)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    __table_args__=(CheckConstraint('weekdays_mask between 1 and 127',name='weekdays_mask_valid'),CheckConstraint('end_date >= start_date',name='rule_dates_valid'),UniqueConstraint('subject_id','title','weekdays_mask','start_date','end_date',name='uq_schedule_rule_definition'))

class Review(Base):
    __tablename__='reviews'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    review_date: Mapped[date]=mapped_column(Date,unique=True,index=True)
    content: Mapped[str]=mapped_column(Text)
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,onupdate=now)

class Reminder(Base):
    __tablename__='review_reminders'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    subject_id: Mapped[str]=mapped_column(ForeignKey('subjects.id'))
    task_id: Mapped[str|None]=mapped_column(ForeignKey('study_tasks.id',ondelete='SET NULL'))
    title: Mapped[str]=mapped_column(String(160))
    due_date: Mapped[date]=mapped_column(Date,index=True)
    repeat_days: Mapped[int|None]=mapped_column(Integer)
    is_active: Mapped[bool]=mapped_column(default=True)
    completed_count: Mapped[int]=mapped_column(Integer,default=0)
    last_completed_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,onupdate=now)
    __table_args__=(CheckConstraint('repeat_days between 1 and 365 or repeat_days is null',name='repeat_days_valid'),)
