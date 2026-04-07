from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.entities.report import Report, ReportSection, Citation
from core.entities.research_task import ResearchTask, TaskStatus, ResearchDepth
from core.interfaces.task_repository import TaskRepository
from infrastructure.db.models import ResearchTaskModel, ReportModel


class PostgresTaskRepository(TaskRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_task(self, task: ResearchTask) -> ResearchTask:
        model = ResearchTaskModel(
            id=task.id,
            user_id=task.user_id,
            query=task.query,
            status=task.status,
            depth=task.depth,
        )
        self.session.add(model)
        await self.session.flush()
        return task

    async def get_task(self, task_id: UUID) -> Optional[ResearchTask]:
        result = await self.session.execute(
            select(ResearchTaskModel).where(ResearchTaskModel.id == task_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def update_task(self, task: ResearchTask) -> ResearchTask:
        result = await self.session.execute(
            select(ResearchTaskModel).where(ResearchTaskModel.id == task.id)
        )
        model = result.scalar_one_or_none()
        if model:
            model.status = task.status
            model.model_used = task.model_used
            model.error_message = task.error_message
            model.started_at = task.started_at
            model.completed_at = task.completed_at
            await self.session.flush()
        return task

    async def list_tasks(self, user_id: UUID, skip: int = 0, limit: int = 20) -> list[ResearchTask]:
        result = await self.session.execute(
            select(ResearchTaskModel)
            .where(ResearchTaskModel.user_id == user_id)
            .offset(skip)
            .limit(limit)
            .order_by(ResearchTaskModel.created_at.desc())
        )
        return [self._to_entity(m) for m in result.scalars().all()]

    async def save_report(self, report: Report) -> Report:
        model = ReportModel(
            id=report.id,
            task_id=report.task_id,
            title=report.title,
            summary=report.summary,
            sections=[
                {"heading": s.heading, "content": s.content,
                 "citations": [{"url": c.source_url, "title": c.title,
                                "excerpt": c.excerpt, "score": c.credibility_score}
                               for c in s.citations]}
                for s in report.sections
            ],
            citations=[],
            version=report.version,
        )
        self.session.add(model)
        await self.session.flush()
        return report

    async def get_report(self, task_id: UUID) -> Optional[Report]:
        result = await self.session.execute(
            select(ReportModel).where(ReportModel.task_id == task_id)
        )
        model = result.scalar_one_or_none()
        return self._report_to_entity(model) if model else None

    async def list_reports(self, user_id: UUID, skip: int = 0, limit: int = 20) -> list[Report]:
        result = await self.session.execute(
            select(ReportModel)
            .join(ResearchTaskModel)
            .where(ResearchTaskModel.user_id == user_id)
            .offset(skip)
            .limit(limit)
            .order_by(ReportModel.created_at.desc())
        )
        return [self._report_to_entity(m) for m in result.scalars().all()]

    def _to_entity(self, model: ResearchTaskModel) -> ResearchTask:
        task = ResearchTask(
            id=model.id,
            user_id=model.user_id,
            query=model.query,
            depth=ResearchDepth(model.depth),
        )
        task.status = TaskStatus(model.status)
        task.model_used = model.model_used
        task.error_message = model.error_message
        task.created_at = model.created_at
        task.started_at = model.started_at
        task.completed_at = model.completed_at
        return task

    def _report_to_entity(self, model: ReportModel) -> Report:
        sections = [
            ReportSection(
                heading=s["heading"],
                content=s["content"],
                citations=[
                    Citation(
                        source_url=c["url"],
                        title=c["title"],
                        excerpt=c["excerpt"],
                        credibility_score=c["score"],
                    )
                    for c in s.get("citations", [])
                ],
            )
            for s in (model.sections or [])
        ]
        return Report(
            id=model.id,
            task_id=model.task_id,
            title=model.title,
            summary=model.summary,
            sections=sections,
            version=model.version,
            export_url=model.export_url,
            created_at=model.created_at,
        )
