from typing import Optional
from uuid import UUID

from core.entities.report import Report
from core.entities.research_task import ResearchTask
from core.interfaces.task_repository import TaskRepository


class GetReportUseCase:
    def __init__(self, repository: TaskRepository):
        self.repository = repository

    async def get_task(self, task_id: UUID) -> Optional[ResearchTask]:
        return await self.repository.get_task(task_id)

    async def get_report(self, task_id: UUID) -> Optional[Report]:
        return await self.repository.get_report(task_id)

    async def list_reports(self, user_id: UUID, skip: int = 0, limit: int = 20) -> list[Report]:
        return await self.repository.list_reports(user_id, skip, limit)
