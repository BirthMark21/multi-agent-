from uuid import UUID

from core.entities.research_task import ResearchTask, TaskStatus
from core.interfaces.task_repository import TaskRepository
from infrastructure.cache.redis_client import RedisClient


class CancelTaskUseCase:
    def __init__(self, repository: TaskRepository, redis: RedisClient):
        self.repository = repository
        self.redis = redis

    async def execute(self, task_id: UUID, user_id: UUID) -> ResearchTask:
        task = await self.repository.get_task(task_id)
        if not task:
            raise ValueError("Task not found")
        if task.user_id != user_id:
            raise PermissionError("Not authorized")
        if task.status not in (TaskStatus.PENDING, TaskStatus.RUNNING):
            raise ValueError(f"Cannot cancel task in status: {task.status}")

        task.cancel()
        await self.repository.update_task(task)
        # Signal Celery worker to stop
        await self.redis.set(f"cancel:{task_id}", "1", ex=300)
        return task
