from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Multi-Agent Research Assistant"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"
    SECRET_KEY: str = "change-me-in-production"

    # JWT
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@postgres:5432/research_db"

    # Redis
    REDIS_URL: str = "redis://redis:6379/0"

    # Celery
    CELERY_BROKER_URL: str = "redis://redis:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://redis:6379/2"
    MAX_CONCURRENT_TASKS: int = 5

    # LLM Provider
    LLM_PROVIDER: str = "deepseek"  # deepseek | kimai | openrouter | ollama
    DEEPSEEK_API_KEY: Optional[str] = None
    DEEPSEEK_MODEL: str = "deepseek-chat"
    KIMAI_API_KEY: Optional[str] = None
    KIMAI_MODEL: str = "kimi-k2-turbo-preview"
    OPENROUTER_API_KEY: Optional[str] = None
    OPENROUTER_MODEL: str = "qwen/qwen3.6-plus:free"

    # Ollama
    OLLAMA_BASE_URL: str = "http://ollama:11434"
    OLLAMA_DEFAULT_MODEL: str = "llama3.1:8b"
    OLLAMA_FALLBACK_MODEL: str = "mistral:7b"

    # ChromaDB
    CHROMA_HOST: str = "chromadb"
    CHROMA_PORT: int = 8001

    # Search
    SEARCH_PROVIDER: str = "duckduckgo"  # duckduckgo | tavily
    TAVILY_API_KEY: Optional[str] = None

    # Embeddings
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # Content Generation
    CONTENT_LLM_MODEL: str = "llama3.1:70b"  # For long-form content
    FAST_LLM_MODEL: str = "mistral:7b"  # For social media, short content
    
    # Image Generation
    STABLE_DIFFUSION_URL: str = "http://stable-diffusion:7860"
    IMAGE_GENERATION_MODEL: str = "sdxl"  # sdxl | flux.1
    
    # Publishing
    WORDPRESS_URL: Optional[str] = None
    WORDPRESS_USERNAME: Optional[str] = None
    WORDPRESS_PASSWORD: Optional[str] = None
    MEDIUM_TOKEN: Optional[str] = None
    GHOST_URL: Optional[str] = None
    GHOST_ADMIN_KEY: Optional[str] = None
    DEVTO_API_KEY: Optional[str] = None
    HASHNODE_API_KEY: Optional[str] = None
    
    # Analytics
    PLAUSIBLE_URL: str = "http://plausible:8000"
    PLAUSIBLE_API_KEY: Optional[str] = None
    
    # Storage
    MEDIA_STORAGE_PATH: str = "/app/media"
    EXPORT_STORAGE_PATH: str = "/app/exports"

    # Audio / TTS (Coqui TTS - open source)
    TTS_ENGINE_URL: str = "http://coqui-tts:5002"
    TTS_DEFAULT_VOICE: str = "tts_models/en/ljspeech/tacotron2-DDC"
    TTS_SPEAKER_ID: Optional[str] = None

    # Video (MoviePy + FFmpeg - open source)
    FFMPEG_PATH: str = "ffmpeg"
    VIDEO_STORAGE_PATH: str = "/app/media/video"
    AUDIO_STORAGE_PATH: str = "/app/media/audio"

    # Brand Theme
    BRAND_THEME_STORAGE_PATH: str = "/app/media/themes"

    # Observability
    JAEGER_HOST: str = "localhost"
    JAEGER_PORT: int = 6831
    SENTRY_DSN: Optional[str] = None
    
    # Logging
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"


settings = Settings()
