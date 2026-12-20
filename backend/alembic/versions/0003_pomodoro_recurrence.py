from alembic import op
import sqlalchemy as sa

revision='0003_pomodoro_recurrence'
down_revision='0002_goals'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('schedule_rules',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('subject_id',sa.String(36),sa.ForeignKey('subjects.id'),nullable=False),
        sa.Column('title',sa.String(160),nullable=False),
        sa.Column('description',sa.Text()),
        sa.Column('estimated_minutes',sa.Integer(),nullable=False),
        sa.Column('priority',sa.String(10),nullable=False),
        sa.Column('weekdays_mask',sa.Integer(),nullable=False),
        sa.Column('start_date',sa.Date(),nullable=False),
        sa.Column('end_date',sa.Date(),nullable=False),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
        sa.CheckConstraint('weekdays_mask between 1 and 127',name='weekdays_mask_valid'),
        sa.CheckConstraint('end_date >= start_date',name='rule_dates_valid'),
        sa.UniqueConstraint('subject_id','title','weekdays_mask','start_date','end_date',name='uq_schedule_rule_definition'))
    op.add_column('study_tasks',sa.Column('recurrence_rule_id',sa.String(36),sa.ForeignKey('schedule_rules.id',ondelete='SET NULL')))
    op.add_column('study_tasks',sa.Column('occurrence_date',sa.Date()))
    op.create_unique_constraint('uq_rule_occurrence','study_tasks',['recurrence_rule_id','occurrence_date'])
    op.add_column('active_timer',sa.Column('mode',sa.String(12),nullable=False,server_default='stopwatch'))
    op.add_column('active_timer',sa.Column('focus_minutes',sa.Integer()))
    op.add_column('active_timer',sa.Column('break_minutes',sa.Integer()))
    op.add_column('active_timer',sa.Column('cycle_start_seconds',sa.Integer(),nullable=False,server_default='0'))
    op.add_column('active_timer',sa.Column('cycles_completed',sa.Integer(),nullable=False,server_default='0'))
    op.add_column('active_timer',sa.Column('break_until',sa.DateTime(timezone=True)))

def downgrade():
    for name in ('break_until','cycles_completed','cycle_start_seconds','break_minutes','focus_minutes','mode'):
        op.drop_column('active_timer',name)
    op.drop_constraint('uq_rule_occurrence','study_tasks',type_='unique')
    op.drop_column('study_tasks','occurrence_date')
    op.drop_column('study_tasks','recurrence_rule_id')
    op.drop_table('schedule_rules')
