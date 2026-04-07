"""Add content creation platform tables

Revision ID: 0002
Revises: 0001
Create Date: 2026-03-30

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Content Templates
    op.create_table(
        'content_templates',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('format', sa.String(50), nullable=False),
        sa.Column('structure', postgresql.JSONB, nullable=False),
        sa.Column('placeholders', postgresql.JSONB, default={}),
        sa.Column('example', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
    )
    
    # Content Pieces
    op.create_table(
        'content_pieces',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('research_task_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('format', sa.String(50), nullable=False),
        sa.Column('template_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('status', sa.String(50), default='draft'),
        sa.Column('tone', sa.String(50), nullable=True),
        sa.Column('seo_score', sa.Float, nullable=True),
        sa.Column('readability_score', sa.Float, nullable=True),
        sa.Column('scheduled_at', sa.DateTime, nullable=True),
        sa.Column('published_at', sa.DateTime, nullable=True),
        sa.Column('platform', sa.String(100), nullable=True),
        sa.Column('external_url', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('updated_at', sa.DateTime, nullable=False),
        sa.ForeignKeyConstraint(['research_task_id'], ['research_tasks.id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['template_id'], ['content_templates.id']),
    )
    op.create_index('ix_content_pieces_user_id', 'content_pieces', ['user_id'])
    op.create_index('ix_content_pieces_status', 'content_pieces', ['status'])
    
    # Media Assets
    op.create_table(
        'media_assets',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('content_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('type', sa.String(50), nullable=False),
        sa.Column('url', sa.String(500), nullable=False),
        sa.Column('alt_text', sa.String(500), nullable=True),
        sa.Column('prompt', sa.Text, nullable=True),
        sa.Column('model_used', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.ForeignKeyConstraint(['content_id'], ['content_pieces.id'], ondelete='CASCADE'),
    )
    
    # SEO Analyses
    op.create_table(
        'seo_analyses',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('content_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('keywords', postgresql.JSONB, default=[]),
        sa.Column('meta_description', sa.String(500), nullable=True),
        sa.Column('readability_score', sa.Float, nullable=True),
        sa.Column('word_count', sa.Integer, nullable=True),
        sa.Column('internal_links', postgresql.JSONB, default=[]),
        sa.Column('external_links', postgresql.JSONB, default=[]),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.ForeignKeyConstraint(['content_id'], ['content_pieces.id'], ondelete='CASCADE'),
    )
    
    # Brand Voices
    op.create_table(
        'brand_voices',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('tone', sa.String(100), nullable=False),
        sa.Column('sample_texts', postgresql.JSONB, default=[]),
        sa.Column('model_path', sa.String(500), nullable=True),
        sa.Column('active', sa.Boolean, default=False),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
    )
    
    # Publish Logs
    op.create_table(
        'publish_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('content_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('platform', sa.String(100), nullable=False),
        sa.Column('status', sa.String(50), nullable=False),
        sa.Column('external_id', sa.String(200), nullable=True),
        sa.Column('published_at', sa.DateTime, nullable=True),
        sa.Column('error', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.ForeignKeyConstraint(['content_id'], ['content_pieces.id'], ondelete='CASCADE'),
    )
    
    # Collaborations
    op.create_table(
        'collaborations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('content_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role', sa.String(50), nullable=False),
        sa.Column('comment', sa.Text, nullable=True),
        sa.Column('status', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.ForeignKeyConstraint(['content_id'], ['content_pieces.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
    )
    
    # Analytics
    op.create_table(
        'analytics',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('content_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('views', sa.Integer, default=0),
        sa.Column('clicks', sa.Integer, default=0),
        sa.Column('shares', sa.Integer, default=0),
        sa.Column('conversions', sa.Integer, default=0),
        sa.Column('date', sa.DateTime, nullable=False),
        sa.ForeignKeyConstraint(['content_id'], ['content_pieces.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_analytics_content_id', 'analytics', ['content_id'])
    op.create_index('ix_analytics_date', 'analytics', ['date'])


def downgrade() -> None:
    op.drop_table('analytics')
    op.drop_table('collaborations')
    op.drop_table('publish_logs')
    op.drop_table('brand_voices')
    op.drop_table('seo_analyses')
    op.drop_table('media_assets')
    op.drop_table('content_pieces')
    op.drop_table('content_templates')
