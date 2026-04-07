from abc import ABC, abstractmethod
from typing import Optional
from uuid import UUID

from core.entities.research_task import ResearchTask
from core.entities.report import Report


class TaskRepository(ABC):
    @abstractmethod
    async def save_task(self, task: ResearchTask) -> ResearchTask:
        ...

    @abstractmethod
    async def get_task(self, task_id: UUID) -> Optional[ResearchTask]:
        ...

    @abstractmethod
    async def update_task(self, task: ResearchTask) -> ResearchTask:
        ...

    @abstractmethod
    async def list_tasks(self, user_id: UUID, skip: int = 0, limit: int = 20) -> list[ResearchTask]:
        ...

    @abstractmethod
    async def save_report(self, report: Report) -> Report:
        ...

    @abstractmethod
    async def get_report(self, task_id: UUID) -> Optional[Report]:
        ...

    @abstractmethod
    async def list_reports(self, user_id: UUID, skip: int = 0, limit: int = 20) -> list[Report]:
        ...
