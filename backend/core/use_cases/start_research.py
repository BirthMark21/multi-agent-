from uuid import UUID

from core.entities.research_task import ResearchTask, ResearchDepth
from core.interfaces.task_repository import TaskRepository
from core.events import TaskCreatedEvent
from infrastructure.events.event_bus import event_bus


class StartResearchUseCase:
    def __init__(self, repository: TaskRepository):
        self.repository = repository

    async def execute(self, query: str, user_id: UUID, depth: str = "quick") -> ResearchTask:
        task = ResearchTask(
            query=query,
            user_id=user_id,
            depth=ResearchDepth(depth),
        )
        task = await self.repository.save_task(task)
        
        # Publish event for cache invalidation and other side effects
        await event_bus.publish(TaskCreatedEvent(
            task_id=task.id,
            user_id=task.user_id,
            query=task.query
        ))
        
        # Dispatch to Celery for async execution
        from infrastructure.tasks.research_tasks import run_research_task
        run_research_task.delay(str(task.id))
        
        return task
