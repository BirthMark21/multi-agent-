"""Celery worker entry point."""
from infrastructure.tasks.celery_app import celery_app
from infrastructure.tasks.research_tasks import run_research_task

# Import all tasks to register them
__all__ = ["celery_app", "run_research_task"]

if __name__ == "__main__":
    celery_app.start()
