from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from config.dependencies import get_current_user, get_search_provider
from infrastructure.db.database import get_db_session
from infrastructure.db.postgres_repository import PostgresTaskRepository
from infrastructure.cache.redis_client import get_redis
from core.use_cases.start_research import StartResearchUseCase
from core.use_cases.get_report import GetReportUseCase
from core.use_cases.cancel_task import CancelTaskUseCase
from services.stream_service import StreamService

router = APIRouter(prefix="/research", tags=["research"])


class StartResearchRequest(BaseModel):
    query: str
    depth: str = "quick"


@router.post("", status_code=201)
async def start_research(
    body: StartResearchRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Simple research endpoint - just call OpenRouter and return result."""
    import structlog
    from config.dependencies import get_llm_provider
    from infrastructure.db.models import ReportModel
    
    logger = structlog.get_logger()
    logger.info("research_started", query=body.query, user_id=str(current_user.id))
    
    try:
        # Get LLM provider (OpenRouter)
        logger.info("getting_llm_provider")
        llm = get_llm_provider()
        logger.info("llm_provider_obtained", provider_type=type(llm).__name__)
        
        # Simple prompt - request bullet format
        prompt = f"""Research this topic and provide a comprehensive summary in clean bullet-point format: {body.query}

Requirements:
- Use simple bullet points (•) not tables or complex markdown
- Keep it concise and scannable
- Focus on key facts and actionable insights
- No excessive formatting or emojis
- Structure: Main points with sub-bullets if needed"""
        
        # Call OpenRouter
        logger.info("calling_llm", model="qwen3.6-plus", prompt_length=len(prompt))
        result = await llm.generate(prompt)
        logger.info("llm_response_received", result_length=len(result))
        
        # Create a task record
        logger.info("creating_task_record")
        repo = PostgresTaskRepository(db)
        use_case = StartResearchUseCase(repo)
        task = await use_case.execute(body.query, current_user.id, body.depth)
        logger.info("task_created", task_id=str(task.id))
        
        # Create a report record so content generation can use it
        logger.info("creating_report_record")
        report = ReportModel(
            task_id=task.id,
            title=body.query,
            summary=result[:500] if len(result) > 500 else result,  # First 500 chars as summary
            sections=[{
                "heading": "Research Summary",
                "content": result,
                "order": 0
            }],
            citations=[],
            version=1
        )
        db.add(report)
        await db.commit()
        await db.refresh(report)
        logger.info("report_created", report_id=str(report.id))
        
        # Update task status to completed
        task.status = "completed"
        task.model_used = "qwen3.6-plus:free"
        await db.commit()
        
        # Return result immediately
        response = {
            "task_id": str(task.id),
            "id": str(task.id),
            "status": "completed",
            "query": task.query,
            "result": result
        }
        logger.info("returning_response", task_id=str(task.id), has_result=bool(result))
        return response
        
    except Exception as e:
        logger.error("research_failed", error=str(e), error_type=type(e).__name__)
        import traceback
        logger.error("traceback", trace=traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Research failed: {str(e)}")


@router.get("/{task_id}")
async def get_research(
    task_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    repo = PostgresTaskRepository(db)
    use_case = GetReportUseCase(repo)
    task = await use_case.get_task(task_id)
    if not task or task.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")

    report = await use_case.get_report(task_id)
    return {
        "task": {"id": str(task.id), "status": task.status, "query": task.query,
                 "depth": task.depth, "model_used": task.model_used,
                 "created_at": task.created_at, "completed_at": task.completed_at},
        "report": report,
    }


@router.delete("/{task_id}", status_code=204)
async def cancel_research(
    task_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    redis=Depends(get_redis),
    current_user=Depends(get_current_user),
):
    repo = PostgresTaskRepository(db)
    use_case = CancelTaskUseCase(repo, redis)
    try:
        await use_case.execute(task_id, current_user.id)
    except (ValueError, PermissionError) as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.websocket("/{task_id}/stream")
async def stream_research(task_id: UUID, websocket: WebSocket, redis=Depends(get_redis)):
    await websocket.accept()
    svc = StreamService(redis)
    try:
        await svc.stream_to_websocket(str(task_id), websocket)
    except WebSocketDisconnect:
        pass
