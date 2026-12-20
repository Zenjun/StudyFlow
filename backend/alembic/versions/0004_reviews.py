from alembic import op
import sqlalchemy as sa

revision='0004_reviews'
down_revision='0003_pomodoro_recurrence'
branch_labels=None
depends_on=None

def upgrade():
    op.create_table('reviews',
        sa.Column('id',sa.String(36),primary_key=True),
        sa.Column('review_date',sa.Date(),nullable=False),
        sa.Column('content',sa.Text(),nullable=False),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
        sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False))
    op.create_index('ix_reviews_review_date','reviews',['review_date'],unique=True)

def downgrade():
    op.drop_index('ix_reviews_review_date',table_name='reviews')
    op.drop_table('reviews')
