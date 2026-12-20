from alembic import op
import sqlalchemy as sa

revision='0001_initial'
down_revision=None
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('subjects',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('name',sa.String(80),nullable=False,unique=True),
        sa.Column('color',sa.String(7),nullable=False),
        sa.Column('description',sa.Text()),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False))
    op.create_table('study_tasks',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('subject_id',sa.String(36),sa.ForeignKey('subjects.id'),nullable=False),
        sa.Column('title',sa.String(160),nullable=False),
        sa.Column('description',sa.Text()),
        sa.Column('scheduled_date',sa.Date(),nullable=False),
        sa.Column('estimated_minutes',sa.Integer(),nullable=False),
        sa.Column('priority',sa.String(10),nullable=False),
        sa.Column('status',sa.String(20),nullable=False),
        sa.Column('completed_at',sa.DateTime(timezone=True)),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False),
        sa.CheckConstraint('estimated_minutes between 1 and 1440'))
    op.create_index('ix_study_tasks_scheduled_date','study_tasks',['scheduled_date'])
    op.create_table('study_sessions',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('subject_id',sa.String(36),sa.ForeignKey('subjects.id'),nullable=False),
        sa.Column('task_id',sa.String(36),sa.ForeignKey('study_tasks.id',ondelete='SET NULL')),
        sa.Column('started_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('ended_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('focused_seconds',sa.Integer(),nullable=False),
        sa.Column('focus_rating',sa.Integer()),
        sa.Column('note',sa.Text()),
        sa.Column('source',sa.String(20),nullable=False),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
    op.create_table('session_intervals',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('session_id',sa.String(36),sa.ForeignKey('study_sessions.id',ondelete='CASCADE'),nullable=False),
        sa.Column('started_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('ended_at',sa.DateTime(timezone=True),nullable=False))
    op.create_index('ix_session_intervals_session_id','session_intervals',['session_id'])
    op.create_table('active_timer',
        sa.Column('id',sa.Integer(),primary_key=True),
        sa.Column('subject_id',sa.String(36),sa.ForeignKey('subjects.id'),nullable=False),
        sa.Column('task_id',sa.String(36),sa.ForeignKey('study_tasks.id',ondelete='SET NULL')),
        sa.Column('state',sa.String(10),nullable=False),
        sa.Column('started_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('running_since',sa.DateTime(timezone=True)),
        sa.Column('accumulated_seconds',sa.Integer(),nullable=False),
        sa.Column('intervals_json',sa.Text(),nullable=False))
    op.create_table('user_settings',
        sa.Column('id',sa.Integer(),primary_key=True),
        sa.Column('daily_target_minutes',sa.Integer(),nullable=False),
        sa.Column('theme',sa.String(10),nullable=False),
        sa.Column('subject_sort',sa.String(10),nullable=False),
        sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False))
    op.create_table('finish_keys',
        sa.Column('key',sa.String(100),primary_key=True),
        sa.Column('session_id',sa.String(36),sa.ForeignKey('study_sessions.id'),nullable=False))

def downgrade():
    op.drop_table('finish_keys')
    op.drop_table('user_settings')
    op.drop_table('active_timer')
    op.drop_index('ix_session_intervals_session_id',table_name='session_intervals')
    op.drop_table('session_intervals')
    op.drop_table('study_sessions')
    op.drop_index('ix_study_tasks_scheduled_date',table_name='study_tasks')
    op.drop_table('study_tasks')
    op.drop_table('subjects')
