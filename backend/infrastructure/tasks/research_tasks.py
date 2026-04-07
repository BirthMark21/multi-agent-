"""Celery tasks for research workflow."""
import asyncio
import structlog
from uuid import UUID

from infrastructure.tasks.celery_app import celery_app
from graph.research_graph import run_graph

logger = structlog.get_logger()


@celery_app.task(bind=True, max_retries=3, name="research.run_task")
def run_research_task(self, task_id: str):
    """
    Execute research workflow asynchronously.
    
    Args:
        task_id: UUID of the research task
    """
    logger.info("celery_task_started", task_id=task_id, task_name=self.name)
    
    try:
        # Run async graph in sync context
        asyncio.run(run_graph(task_id))
        logger.info("celery_task_completed", task_id=task_id)
        return {"status": "completed", "task_id": task_id}
        
    except Exception as e:
        logger.error("celery_task_failed", task_id=task_id, error=str(e))
        
        # Retry with exponential backoff
        try:
            self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
        except self.MaxRetriesExceededError:
            logger.error("celery_task_max_retries", task_id=task_id)
            return {"status": "failed", "task_id": task_id, "error": str(e)}
