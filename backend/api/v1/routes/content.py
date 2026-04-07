from uuid import UUID
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from config.dependencies import get_current_user, get_llm_provider
from infrastructure.db.database import get_db_session
from infrastructure.db.models import ContentPieceModel, ContentTemplateModel
from infrastructure.db.postgres_repository import PostgresTaskRepository
from infrastructure.cache.redis_client import get_redis
from services.content_generator_service import ContentGeneratorService
from services.seo_analyzer_service import SEOAnalyzerService
from services.image_generator_service import ImageGeneratorService

router = APIRouter(prefix="/content", tags=["content"])


class GenerateContentRequest(BaseModel):
    research_task_id: Optional[UUID] = None
    format: str  # blog, social_twitter, social_linkedin, video_script, newsletter
    tone: str = "professional"
    target_length: Optional[int] = None
    keywords: Optional[list[str]] = None
    platform: Optional[str] = None


class UpdateContentRequest(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    status: Optional[str] = None
    tone: Optional[str] = None


@router.post("", status_code=201)
async def generate_content(
    body: GenerateContentRequest,
    db: AsyncSession = Depends(get_db_session),
    redis=Depends(get_redis),
    llm=Depends(get_llm_provider),
    current_user=Depends(get_current_user),
):
    """Generate content from research data."""
    # Get research report
    if body.research_task_id:
        repo = PostgresTaskRepository(db)
        report = await repo.get_report(body.research_task_id)
        if not report:
            raise HTTPException(status_code=404, detail="Research report not found")
        
        report_data = {
            "title": report.title,
            "summary": report.summary,
            "sections": [
                {"heading": s.heading, "content": s.content}
                for s in report.sections
            ]
        }
    else:
        raise HTTPException(status_code=400, detail="research_task_id required")
    
    # Generate content
    generator = ContentGeneratorService(llm, redis)
    
    if body.format == "blog":
        content = await generator.generate_blog(
            report_data,
            tone=body.tone,
            target_length=body.target_length or 2000,
            keywords=body.keywords or [],
        )
        title = report_data["title"]
    elif body.format.startswith("social_"):
        platform = body.format.split("_", 1)[1]
        content = await generator.generate_social(report_data, platform=platform, tone=body.tone)
        title = f"{platform.title()} Post: {report_data['title'][:50]}"
    elif body.format == "video_script":
        content = await generator.generate_video_script(
            report_data, video_length=body.target_length or 10, tone=body.tone
        )
        title = f"Video: {report_data['title']}"
    elif body.format in ("newsletter", "presentation", "landing_page",
                         "ad_copy_google", "ad_copy_facebook", "ad_copy_linkedin"):
        content = await generator.generate(body.format, report_data, tone=body.tone)
        title = f"{body.format.replace('_', ' ').title()}: {report_data['title'][:50]}"
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported format: {body.format}")
    
    # Analyze SEO
    seo_service = SEOAnalyzerService()
    seo_analysis = seo_service.analyze(content, title)
    
    # Save content
    content_piece = ContentPieceModel(
        research_task_id=body.research_task_id,
        user_id=current_user.id,
        title=title,
        content=content,
        format=body.format,
        tone=body.tone,
        seo_score=seo_analysis.get("readability_score", {}).get("flesch_reading_ease", 0),
        readability_score=seo_analysis.get("readability_score", {}).get("flesch_kincaid_grade", 0),
        status="draft",
    )
    
    db.add(content_piece)
    await db.commit()
    await db.refresh(content_piece)
    
    return {
        "id": str(content_piece.id),
        "title": content_piece.title,
        "content": content_piece.content,
        "format": content_piece.format,
        "status": content_piece.status,
        "seo_analysis": seo_analysis,
    }


@router.get("")
async def list_content(
    skip: int = 0,
    limit: int = 20,
    format: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """List user's content pieces."""
    query = select(ContentPieceModel).where(ContentPieceModel.user_id == current_user.id)
    
    if format:
        query = query.where(ContentPieceModel.format == format)
    if status:
        query = query.where(ContentPieceModel.status == status)
    
    query = query.offset(skip).limit(limit).order_by(ContentPieceModel.created_at.desc())
    
    result = await db.execute(query)
    content_pieces = result.scalars().all()
    
    return {
        "content": [
            {
                "id": str(c.id),
                "title": c.title,
                "format": c.format,
                "status": c.status,
                "created_at": c.created_at,
                "scheduled_at": c.scheduled_at,
            }
            for c in content_pieces
        ],
        "total": len(content_pieces),
    }


@router.get("/{content_id}")
async def get_content(
    content_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Get content piece by ID."""
    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    return {
        "id": str(content.id),
        "title": content.title,
        "content": content.content,
        "format": content.format,
        "status": content.status,
        "tone": content.tone,
        "seo_score": content.seo_score,
        "readability_score": content.readability_score,
        "created_at": content.created_at,
        "updated_at": content.updated_at,
    }


@router.put("/{content_id}")
async def update_content(
    content_id: UUID,
    body: UpdateContentRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Update content piece."""
    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    if body.title:
        content.title = body.title
    if body.content:
        content.content = body.content
    if body.status:
        content.status = body.status
    if body.tone:
        content.tone = body.tone
    
    await db.commit()
    await db.refresh(content)
    
    return {"id": str(content.id), "status": "updated"}


@router.delete("/{content_id}")
async def delete_content(
    content_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Delete content piece."""
    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    await db.delete(content)
    await db.commit()
    
    return {"status": "deleted"}


@router.post("/{content_id}/repurpose")
async def repurpose_content(
    content_id: UUID,
    target_format: str,
    db: AsyncSession = Depends(get_db_session),
    redis=Depends(get_redis),
    llm=Depends(get_llm_provider),
    current_user=Depends(get_current_user),
):
    """Repurpose content to different format."""
    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    generator = ContentGeneratorService(llm, redis)
    repurposed = await generator.repurpose_content(
        content.content,
        content.format,
        target_format,
        content.tone or "professional",
    )
    
    # Create new content piece
    new_content = ContentPieceModel(
        research_task_id=content.research_task_id,
        user_id=current_user.id,
        title=f"{content.title} ({target_format})",
        content=repurposed,
        format=target_format,
        tone=content.tone,
        status="draft",
    )
    
    db.add(new_content)
    await db.commit()
    await db.refresh(new_content)
    
    return {
        "id": str(new_content.id),
        "title": new_content.title,
        "content": new_content.content,
        "format": new_content.format,
    }


class ScheduleContentRequest(BaseModel):
    scheduled_at: str  # ISO datetime string
    platform: str


@router.post("/{content_id}/schedule")
async def schedule_content(
    content_id: UUID,
    body: ScheduleContentRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Schedule content for publishing."""
    from datetime import datetime
    from services.calendar_service import CalendarService

    scheduled_at = datetime.fromisoformat(body.scheduled_at)
    svc = CalendarService(db)
    try:
        content = await svc.schedule_content(content_id, scheduled_at, body.platform, current_user.id)
        return {"id": str(content.id), "scheduled_at": content.scheduled_at, "status": content.status}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{content_id}/publish")
async def publish_content_immediately(
    content_id: UUID,
    platform: str,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Publish content immediately to a platform."""
    from datetime import datetime
    from services.publisher_service import PublisherService

    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")

    publisher = PublisherService()
    publish_methods = {
        "wordpress": publisher.publish_to_wordpress,
        "medium": publisher.publish_to_medium,
        "ghost": publisher.publish_to_ghost,
        "devto": publisher.publish_to_devto,
    }

    method = publish_methods.get(platform)
    if not method:
        raise HTTPException(status_code=400, detail=f"Unsupported platform: {platform}")

    pub_result = await method(title=content.title, content=content.content)

    if pub_result.get("success"):
        content.status = "published"
        content.platform = platform
        content.external_url = pub_result.get("url")
        content.published_at = datetime.utcnow()
        await db.commit()

    return pub_result


@router.get("/{content_id}/export")
async def export_content(
    content_id: UUID,
    format: str = "markdown",  # markdown, docx, json, html
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Export content piece in various formats."""
    from fastapi.responses import FileResponse
    from services.export_service import ExportService

    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")

    svc = ExportService()

    if format == "docx":
        path = svc.export_content_docx(content.title, content.content, str(content_id))
        return FileResponse(path, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", filename=f"{content.title[:50]}.docx")
    elif format == "json":
        import json
        from fastapi.responses import JSONResponse
        return JSONResponse({"id": str(content.id), "title": content.title, "content": content.content, "format": content.format})
    elif format == "html":
        from fastapi.responses import HTMLResponse
        import markdown
        html_body = markdown.markdown(content.content)
        return HTMLResponse(f"<html><head><title>{content.title}</title></head><body><h1>{content.title}</h1>{html_body}</body></html>")
    else:
        # Markdown
        from pathlib import Path
        from fastapi.responses import FileResponse
        path = Path("/tmp/exports") / f"content_{content_id}.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(f"# {content.title}\n\n{content.content}")
        return FileResponse(str(path), media_type="text/markdown", filename=f"{content.title[:50]}.md")
