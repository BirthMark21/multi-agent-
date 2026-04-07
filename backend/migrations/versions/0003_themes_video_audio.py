"""Add brand_themes, video_assets, audio_assets tables

Revision ID: 0003
Revises: 0002
Create Date: 2026-03-30
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'brand_themes',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('primary_color', sa.String(7), default='#4F46E5'),
        sa.Column('secondary_color', sa.String(7), default='#7C3AED'),
        sa.Column('accent_color', sa.String(7), default='#06B6D4'),
        sa.Column('background_color', sa.String(7), default='#FFFFFF'),
        sa.Column('text_color', sa.String(7), default='#111827'),
        sa.Column('font_heading', sa.String(100), default='Calibri'),
        sa.Column('font_body', sa.String(100), default='Calibri'),
        sa.Column('logo_path', sa.String(500), nullable=True),
        sa.Column('slide_layout', sa.String(50), default='modern'),
        sa.Column('slide_transition', sa.String(50), default='fade'),
        sa.Column('video_intro_path', sa.String(500), nullable=True),
        sa.Column('video_outro_path', sa.String(500), nullable=True),
        sa.Column('video_bg_music_path', sa.String(500), nullable=True),
        sa.Column('lower_third_style', sa.String(50), default='minimal'),
        sa.Column('tts_voice', sa.String(200), nullable=True),
        sa.Column('podcast_intro_path', sa.String(500), nullable=True),
        sa.Column('podcast_outro_path', sa.String(500), nullable=True),
        sa.Column('podcast_bg_music_path', sa.String(500), nullable=True),
        sa.Column('active', sa.Boolean, default=False),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('updated_at', sa.DateTime, nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
    )
    op.create_index('ix_brand_themes_user_id', 'brand_themes', ['user_id'])

    op.create_table(
        'video_assets',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('content_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('type', sa.String(50), nullable=False),
        sa.Column('file_path', sa.String(500), nullable=False),
        sa.Column('duration_seconds', sa.Float, nullable=True),
        sa.Column('resolution', sa.String(20), default='1920x1080'),
        sa.Column('brand_theme_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('script', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.ForeignKeyConstraint(['content_id'], ['content_pieces.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['brand_theme_id'], ['brand_themes.id'], ondelete='SET NULL'),
    )

    op.create_table(
        'audio_assets',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('content_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('type', sa.String(50), nullable=False),
        sa.Column('file_path', sa.String(500), nullable=False),
        sa.Column('duration_seconds', sa.Float, nullable=True),
        sa.Column('voice_id', sa.String(200), nullable=True),
        sa.Column('brand_theme_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('script', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.ForeignKeyConstraint(['content_id'], ['content_pieces.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['brand_theme_id'], ['brand_themes.id'], ondelete='SET NULL'),
    )


def downgrade() -> None:
    op.drop_table('audio_assets')
    op.drop_table('video_assets')
    op.drop_table('brand_themes')
