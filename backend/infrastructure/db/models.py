import uuid
from datetime import datetime
from sqlalchemy import String, Text, Float, Integer, ForeignKey, DateTime, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from infrastructure.db.database import Base
from core.entities.research_task import TaskStatus, ResearchDepth


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    tasks: Mapped[list["ResearchTaskModel"]] = relationship(back_populates="user")


class ResearchTaskModel(Base):
    __tablename__ = "research_tasks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    query: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(SAEnum(TaskStatus), default=TaskStatus.PENDING)
    depth: Mapped[str] = mapped_column(SAEnum(ResearchDepth), default=ResearchDepth.QUICK)
    model_used: Mapped[str] = mapped_column(String(100), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    user: Mapped["UserModel"] = relationship(back_populates="tasks")
    report: Mapped["ReportModel"] = relationship(back_populates="task", uselist=False)
    agent_logs: Mapped[list["AgentLogModel"]] = relationship(back_populates="task")


class ReportModel(Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("research_tasks.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    sections: Mapped[dict] = mapped_column(JSONB, default=list)
    citations: Mapped[dict] = mapped_column(JSONB, default=list)
    version: Mapped[int] = mapped_column(Integer, default=1)
    export_url: Mapped[str] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    task: Mapped["ResearchTaskModel"] = relationship(back_populates="report")


class AgentLogModel(Base):
    __tablename__ = "agent_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("research_tasks.id"), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    action: Mapped[str] = mapped_column(String(200), nullable=False)
    input_data: Mapped[dict] = mapped_column(JSONB, nullable=True)
    output_data: Mapped[dict] = mapped_column(JSONB, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    task: Mapped["ResearchTaskModel"] = relationship(back_populates="agent_logs")


class ContentTemplateModel(Base):
    __tablename__ = "content_templates"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    format: Mapped[str] = mapped_column(String(50), nullable=False)  # blog, social, email, landing_page
    structure: Mapped[dict] = mapped_column(JSONB, nullable=False)
    placeholders: Mapped[dict] = mapped_column(JSONB, default=dict)
    example: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ContentPieceModel(Base):
    __tablename__ = "content_pieces"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    research_task_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("research_tasks.id"), nullable=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    format: Mapped[str] = mapped_column(String(50), nullable=False)
    template_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("content_templates.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="draft")  # draft, review, scheduled, published
    tone: Mapped[str] = mapped_column(String(50), nullable=True)
    seo_score: Mapped[float] = mapped_column(Float, nullable=True)
    readability_score: Mapped[float] = mapped_column(Float, nullable=True)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    published_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    platform: Mapped[str] = mapped_column(String(100), nullable=True)
    external_url: Mapped[str] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user: Mapped["UserModel"] = relationship()
    media_assets: Mapped[list["MediaAssetModel"]] = relationship(back_populates="content")
    seo_analysis: Mapped["SEOAnalysisModel"] = relationship(back_populates="content", uselist=False)
    analytics: Mapped[list["AnalyticsModel"]] = relationship(back_populates="content")


class MediaAssetModel(Base):
    __tablename__ = "media_assets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("content_pieces.id"), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # image, chart, infographic
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    alt_text: Mapped[str] = mapped_column(String(500), nullable=True)
    prompt: Mapped[str] = mapped_column(Text, nullable=True)
    model_used: Mapped[str] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    content: Mapped["ContentPieceModel"] = relationship(back_populates="media_assets")


class SEOAnalysisModel(Base):
    __tablename__ = "seo_analyses"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("content_pieces.id"), nullable=False)
    keywords: Mapped[dict] = mapped_column(JSONB, default=list)
    meta_description: Mapped[str] = mapped_column(String(500), nullable=True)
    readability_score: Mapped[float] = mapped_column(Float, nullable=True)
    word_count: Mapped[int] = mapped_column(Integer, nullable=True)
    internal_links: Mapped[dict] = mapped_column(JSONB, default=list)
    external_links: Mapped[dict] = mapped_column(JSONB, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    content: Mapped["ContentPieceModel"] = relationship(back_populates="seo_analysis")


class BrandVoiceModel(Base):
    __tablename__ = "brand_voices"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    tone: Mapped[str] = mapped_column(String(100), nullable=False)
    sample_texts: Mapped[dict] = mapped_column(JSONB, default=list)
    model_path: Mapped[str] = mapped_column(String(500), nullable=True)
    active: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["UserModel"] = relationship()


class PublishLogModel(Base):
    __tablename__ = "publish_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("content_pieces.id"), nullable=False)
    platform: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False)  # success, failed, pending
    external_id: Mapped[str] = mapped_column(String(200), nullable=True)
    published_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    error: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class CollaborationModel(Base):
    __tablename__ = "collaborations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("content_pieces.id"), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)  # writer, editor, reviewer, viewer
    comment: Mapped[str] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=True)  # pending, approved, rejected
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AnalyticsModel(Base):
    __tablename__ = "analytics"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("content_pieces.id"), nullable=False)
    views: Mapped[int] = mapped_column(Integer, default=0)
    clicks: Mapped[int] = mapped_column(Integer, default=0)
    shares: Mapped[int] = mapped_column(Integer, default=0)
    conversions: Mapped[int] = mapped_column(Integer, default=0)
    date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    content: Mapped["ContentPieceModel"] = relationship(back_populates="analytics")


class BrandThemeModel(Base):
    """Stores brand theme configuration for PPT, video, and audio production."""
    __tablename__ = "brand_themes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    # Visual identity
    primary_color: Mapped[str] = mapped_column(String(7), default="#4F46E5")   # hex
    secondary_color: Mapped[str] = mapped_column(String(7), default="#7C3AED")
    accent_color: Mapped[str] = mapped_column(String(7), default="#06B6D4")
    background_color: Mapped[str] = mapped_column(String(7), default="#FFFFFF")
    text_color: Mapped[str] = mapped_column(String(7), default="#111827")
    font_heading: Mapped[str] = mapped_column(String(100), default="Calibri")
    font_body: Mapped[str] = mapped_column(String(100), default="Calibri")
    logo_path: Mapped[str] = mapped_column(String(500), nullable=True)
    # PPT-specific
    slide_layout: Mapped[str] = mapped_column(String(50), default="modern")   # modern, minimal, bold, corporate
    slide_transition: Mapped[str] = mapped_column(String(50), default="fade")
    # Video-specific
    video_intro_path: Mapped[str] = mapped_column(String(500), nullable=True)
    video_outro_path: Mapped[str] = mapped_column(String(500), nullable=True)
    video_bg_music_path: Mapped[str] = mapped_column(String(500), nullable=True)
    lower_third_style: Mapped[str] = mapped_column(String(50), default="minimal")
    # Audio / Podcast
    tts_voice: Mapped[str] = mapped_column(String(200), nullable=True)
    podcast_intro_path: Mapped[str] = mapped_column(String(500), nullable=True)
    podcast_outro_path: Mapped[str] = mapped_column(String(500), nullable=True)
    podcast_bg_music_path: Mapped[str] = mapped_column(String(500), nullable=True)
    # Meta
    active: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user: Mapped["UserModel"] = relationship()


class AudioAssetModel(Base):
    """TTS-generated audio files and podcast episodes."""
    __tablename__ = "audio_assets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("content_pieces.id"), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)   # tts, podcast, podcast_episode
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=True)
    voice_id: Mapped[str] = mapped_column(String(200), nullable=True)
    brand_theme_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("brand_themes.id"), nullable=True)
    script: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    content: Mapped["ContentPieceModel"] = relationship()


class VideoAssetModel(Base):
    """Generated video files (slideshow, explainer, short-form)."""
    __tablename__ = "video_assets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    content_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("content_pieces.id"), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)   # slideshow, explainer, short, reel
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=True)
    resolution: Mapped[str] = mapped_column(String(20), default="1920x1080")
    brand_theme_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("brand_themes.id"), nullable=True)
    script: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    content: Mapped["ContentPieceModel"] = relationship()
