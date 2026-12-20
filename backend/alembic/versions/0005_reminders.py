from alembic import op
import sqlalchemy as sa

revision='0005_reminders'
down_revision='0004_reviews'
branch_labels=None
depends_on=None

def upgrade():
    op.add_column('user_settings',sa.Column('browser_reminders_enabled',sa.Boolean(),nullable=False,server_default=sa.false()))
    op.create_table('review_reminders',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('subject_id',sa.String(36),sa.ForeignKey('subjects.id'),nullable=False),
        sa.Column('task_id',sa.String(36),sa.ForeignKey('study_tasks.id',ondelete='SET NULL')),
        sa.Column('title',sa.String(160),nullable=False),
        sa.Column('due_date',sa.Date(),nullable=False),
        sa.Column('repeat_days',sa.Integer()),
        sa.Column('is_active',sa.Boolean(),nullable=False),
        sa.Column('completed_count',sa.Integer(),nullable=False),
        sa.Column('last_completed_at',sa.DateTime(timezone=True)),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False),
        sa.CheckConstraint('repeat_days between 1 and 365 or repeat_days is null',name='repeat_days_valid'))
    op.create_index('ix_review_reminders_due_date','review_reminders',['due_date'])

def downgrade():
    op.drop_index('ix_review_reminders_due_date',table_name='review_reminders')
    op.drop_table('review_reminders')
    op.drop_column('user_settings','browser_reminders_enabled')
