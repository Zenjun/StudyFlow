from alembic import op
from app.db import Base
from app import models
revision='0001_initial'
down_revision=None
branch_labels=None
depends_on=None
initial_tables = [Base.metadata.tables[name] for name in ('subjects', 'study_tasks', 'study_sessions', 'session_intervals', 'active_timer', 'user_settings', 'finish_keys')]
def upgrade(): Base.metadata.create_all(op.get_bind(), tables=initial_tables)
def downgrade(): Base.metadata.drop_all(op.get_bind(), tables=list(reversed(initial_tables)))
