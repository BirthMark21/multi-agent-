import structlog
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from config.settings import settings
from infrastructure.db.database import engine
from infrastructure.db.models import Base
from infrastructure.cache.redis_client import redis_client
from infrastructure.observability import setup_tracing, setup_structured_logging
from infrastructure.observability.error_tracking import setup_error_tracking
from infrastructure.cache.cache_warmer import cache_warmer
from api.v1.routes import (
    auth, research, reports, content, media, publish,
    calendar, templates, seo, analytics, brand,
    themes, video, podcast, collaboration,
)
from api.v1.middleware.logging import logging_middleware
from api.v1.middleware.rate_limit import rate_limit_middleware
from config.dependencies import get_llm_provider

# Setup observability - SIMPLIFIED for testing
setup_structured_logging()
# setup_tracing()  # Disabled - causes errors
# setup_error_tracking()  # Disabled - optional

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("app_starting", version=settings.APP_VERSION, environment=settings.ENVIRONMENT)
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await redis_client.connect()

    # Subscribe event handlers
    from infrastructure.cache.event_invalidation import cache_invalidation_handler
    from infrastructure.events.event_bus import event_bus
    from core.events import (
        TaskCompletedEvent, TaskFailedEvent, ReportCreatedEvent,
        ReportUpdatedEvent, ContentCreatedEvent, ContentPublishedEvent
    )
    
    event_bus.subscribe(TaskCompletedEvent, cache_invalidation_handler.handle)
    event_bus.subscribe(TaskFailedEvent, cache_invalidation_handler.handle)
    event_bus.subscribe(ReportCreatedEvent, cache_invalidation_handler.handle)
    event_bus.subscribe(ReportUpdatedEvent, cache_invalidation_handler.handle)
    event_bus.subscribe(ContentCreatedEvent, cache_invalidation_handler.handle)
    event_bus.subscribe(ContentPublishedEvent, cache_invalidation_handler.handle)
    
    logger.info("event_handlers_registered")

    # Warm cache on startup - DISABLED for testing
    # try:
    #     await cache_warmer.warm_all()
    # except Exception as e:
    #     logger.warning("cache_warming_failed_on_startup", error=str(e))

    llm = get_llm_provider()
    healthy = await llm.health_check()
    if not healthy:
        logger.warning("ollama_not_available_on_startup")
    else:
        logger.info("ollama_health_check_passed")

    logger.info("app_started", version=settings.APP_VERSION)
    yield

    # Shutdown
    logger.info("app_shutting_down")
    await redis_client.disconnect()
    await engine.dispose()
    logger.info("app_stopped")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# TEMPORARY: Middleware removed for testing to avoid timeout issues
# TODO: Re-enable after testing
app.middleware("http")(rate_limit_middleware)
app.middleware("http")(logging_middleware)

# Prometheus metrics at /metrics
Instrumentator().instrument(app).expose(app)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(research.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
app.include_router(content.router, prefix="/api/v1")
app.include_router(media.router, prefix="/api/v1")
app.include_router(publish.router, prefix="/api/v1")
app.include_router(calendar.router, prefix="/api/v1")
app.include_router(templates.router, prefix="/api/v1")
app.include_router(seo.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")
app.include_router(brand.router, prefix="/api/v1")
app.include_router(themes.router, prefix="/api/v1")
app.include_router(video.router, prefix="/api/v1")
app.include_router(podcast.router, prefix="/api/v1")
app.include_router(collaboration.router, prefix="/api/v1")


@app.get("/health")
async def simple_health():
    """Simple health check without dependencies"""
    return {"status": "ok"}


@app.get("/api/v1/system/health")
async def health():
    llm = get_llm_provider()
    ollama_ok = await llm.health_check()
    return {"status": "ok", "ollama": ollama_ok, "version": settings.APP_VERSION}


@app.get("/api/v1/system/models")
async def list_models():
    llm = get_llm_provider()
    models = await llm.list_models()
    return {"models": models}
