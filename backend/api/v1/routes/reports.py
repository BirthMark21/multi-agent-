from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from config.dependencies import get_current_user
from infrastructure.db.database import get_db_session
from infrastructure.db.postgres_repository import PostgresTaskRepository
from core.use_cases.get_report import GetReportUseCase
from services.export_service import ExportService

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("")
async def list_reports(
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    repo = PostgresTaskRepository(db)
    use_case = GetReportUseCase(repo)
    reports = await use_case.list_reports(current_user.id, skip, limit)
    return {"reports": reports, "total": len(reports)}


@router.get("/{report_id}")
async def get_report(
    report_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    repo = PostgresTaskRepository(db)
    report = await repo.get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.get("/{report_id}/export")
async def export_report(
    report_id: UUID,
    format: str = "pdf",
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Export report in multiple formats: pdf, markdown, docx, pptx, json, html."""
    repo = PostgresTaskRepository(db)
    report = await repo.get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    svc = ExportService()

    if format == "pdf":
        path = svc.export_pdf(report)
        return FileResponse(path, media_type="application/pdf", filename=f"report-{report_id}.pdf")
    elif format == "docx":
        path = svc.export_docx(report)
        return FileResponse(path, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", filename=f"report-{report_id}.docx")
    elif format == "pptx":
        path = svc.export_pptx(report)
        return FileResponse(path, media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation", filename=f"report-{report_id}.pptx")
    elif format == "json":
        path = svc.export_json(report)
        return FileResponse(path, media_type="application/json", filename=f"report-{report_id}.json")
    elif format == "html":
        md_path = svc.export_markdown(report)
        from pathlib import Path
        md_text = Path(md_path).read_text()
        html = svc._md_to_html(md_text, report.title)
        from fastapi.responses import HTMLResponse
        return HTMLResponse(html)
    else:
        path = svc.export_markdown(report)
        return FileResponse(path, media_type="text/markdown", filename=f"report-{report_id}.md")


@router.get("/rss/feed")
async def get_rss_feed(
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Get RSS feed of all reports."""
    from fastapi.responses import Response
    repo = PostgresTaskRepository(db)
    reports = await repo.list_reports(current_user.id, skip=0, limit=50)
    svc = ExportService()
    path = svc.export_rss(reports)
    from pathlib import Path
    content = Path(path).read_text()
    return Response(content=content, media_type="application/rss+xml")
