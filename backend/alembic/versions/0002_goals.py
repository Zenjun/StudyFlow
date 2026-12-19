from alembic import op
import sqlalchemy as sa

revision = '0002_goals'
down_revision = '0001_initial'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('goals',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('title', sa.String(160), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('target_date', sa.Date(), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint('target_date >= start_date', name='goal_dates_valid'))
    op.create_table('milestones',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('goal_id', sa.String(36), sa.ForeignKey('goals.id', ondelete='CASCADE'), nullable=False),
        sa.Column('title', sa.String(160), nullable=False),
        sa.Column('sort_order', sa.Integer(), nullable=False),
        sa.Column('is_completed', sa.Boolean(), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True)))
    op.create_index('ix_milestones_goal_id', 'milestones', ['goal_id'])

def downgrade():
    op.drop_index('ix_milestones_goal_id', table_name='milestones')
    op.drop_table('milestones')
    op.drop_table('goals')
