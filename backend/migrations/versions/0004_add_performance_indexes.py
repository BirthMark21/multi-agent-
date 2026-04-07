"""Add performance indexes for critical queries.

Revision ID: 0004
Revises: 0003
Create Date: 2025-04-01 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Research tasks indexes
    op.create_index(
        'idx_research_tasks_user_status',
        'research_tasks',
        ['user_id', 'status', sa.desc('created_at')],
        postgresql_using='btree'
    )
    
    # Content pieces indexes
    op.create_index(
        'idx_content_pieces_user_status',
        'content_pieces',
        ['user_id', 'status', sa.desc('created_at')],
        postgresql_using='btree'
    )
    
    # Analytics indexes
    op.create_index(
        'idx_analytics_content_date',
        'analytics',
        ['content_id', sa.desc('date')],
        postgresql_using='btree'
    )
    
    # Agent logs indexes
    op.create_index(
        'idx_agent_logs_task_timestamp',
        'agent_logs',
        ['task_id', sa.desc('timestamp')],
        postgresql_using='btree'
    )
    
    # Publish logs indexes
    op.create_index(
        'idx_publish_logs_content_platform',
        'publish_logs',
        ['content_id', 'platform'],
        postgresql_using='btree'
    )


def downgrade() -> None:
    op.drop_index('idx_research_tasks_user_status', table_name='research_tasks')
    op.drop_index('idx_content_pieces_user_status', table_name='content_pieces')
    op.drop_index('idx_analytics_content_date', table_name='analytics')
    op.drop_index('idx_agent_logs_task_timestamp', table_name='agent_logs')
    op.drop_index('idx_publish_logs_content_platform', table_name='publish_logs')
