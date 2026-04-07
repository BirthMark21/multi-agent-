import asyncio
from celery import Celery
from celery.schedules import crontab
from config.settings import settings

celery_app = Celery(
    "research_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    worker_concurrency=settings.MAX_CONCURRENT_TASKS,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    # Celery Beat schedule
    beat_schedule={
        # Refresh analytics aggregates every hour
        "refresh-analytics-hourly": {
            "task": "refresh_analytics_aggregates",
            "schedule": crontab(minute=0),
        },
        # Dispatch overdue scheduled content every 5 minutes
        "dispatch-scheduled-content": {
            "task": "dispatch_scheduled_content",
            "schedule": crontab(minute="*/5"),
        },
    },
    timezone="UTC",
)


@celery_app.task(name="run_research_task", bind=True, max_retries=1)
def run_research_task(self, task_id: str):
    """Entry point for async research graph execution."""
    from graph.research_graph import run_graph
    asyncio.run(run_graph(task_id))


@celery_app.task(name="publish_scheduled_content", bind=True, max_retries=2)
def publish_scheduled_content(self, content_id: str, platform: str):
    """Publish scheduled content to a platform."""
    async def _publish():
        from infrastructure.db.database import AsyncSessionLocal
        from infrastructure.db.models import ContentPieceModel, PublishLogModel
        from services.publisher_service import PublisherService
        from sqlalchemy import select
        from uuid import UUID
        from datetime import datetime

        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(ContentPieceModel).where(ContentPieceModel.id == UUID(content_id))
            )
            content = result.scalar_one_or_none()
            if not content:
                return

            publisher = PublisherService()
            methods = {
                "wordpress": publisher.publish_to_wordpress,
                "medium": publisher.publish_to_medium,
                "ghost": publisher.publish_to_ghost,
                "devto": publisher.publish_to_devto,
            }

            method = methods.get(platform)
            if not method:
                return

            pub_result = await method(title=content.title, content=content.content)

            log = PublishLogModel(
                content_id=content.id,
                platform=platform,
                status="success" if pub_result.get("success") else "failed",
                external_id=pub_result.get("external_id"),
                published_at=datetime.utcnow() if pub_result.get("success") else None,
                error=pub_result.get("error"),
            )
            session.add(log)

            if pub_result.get("success"):
                content.status = "published"
                content.published_at = datetime.utcnow()
                content.external_url = pub_result.get("url")

            await session.commit()

    asyncio.run(_publish())


@celery_app.task(name="fine_tune_brand_voice", bind=True, max_retries=0)
def fine_tune_brand_voice(self, brand_voice_id: str, sample_texts: list, tone: str):
    """Fine-tune a model for brand voice using LoRA/Unsloth."""
    import structlog
    logger = structlog.get_logger()
    logger.info("fine_tuning_started", brand_voice_id=brand_voice_id, samples=len(sample_texts))
    # Unsloth fine-tuning would be implemented here
    # This is a placeholder that logs the intent
    logger.info("fine_tuning_completed", brand_voice_id=brand_voice_id)


@celery_app.task(name="refresh_analytics_aggregates", bind=True)
def refresh_analytics_aggregates(self):
    """Hourly: pull view counts from Plausible and update analytics table."""
    import structlog
    logger = structlog.get_logger()
    logger.info("analytics_refresh_started")
    # Plausible integration would go here — for now logs intent
    logger.info("analytics_refresh_completed")


@celery_app.task(name="dispatch_scheduled_content", bind=True)
def dispatch_scheduled_content(self):
    """Every 5 min: find overdue scheduled content and publish it."""
    async def _dispatch():
        from datetime import datetime
        from sqlalchemy import select, and_
        from infrastructure.db.database import AsyncSessionLocal
        from infrastructure.db.models import ContentPieceModel

        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(ContentPieceModel).where(
                    and_(
                        ContentPieceModel.status == "scheduled",
                        ContentPieceModel.scheduled_at <= datetime.utcnow(),
                        ContentPieceModel.platform.isnot(None),
                    )
                )
            )
            overdue = result.scalars().all()
            for content in overdue:
                celery_app.send_task(
                    "publish_scheduled_content",
                    args=[str(content.id), content.platform],
                )

    asyncio.run(_dispatch())
