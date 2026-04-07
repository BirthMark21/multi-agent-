import asyncio
from datetime import datetime
from uuid import UUID

import structlog
from langgraph.graph import StateGraph, END

from config.settings import settings
from graph.state import ResearchState
from agents.planner import PlannerAgent
from agents.search import SearchAgent
from agents.scraper import ScraperAgent
from agents.analyst import AnalystAgent
from agents.critic import CriticAgent
from agents.writer import WriterAgent
from infrastructure.llm.ollama_provider import OllamaProvider
from infrastructure.search.duckduckgo_provider import DuckDuckGoProvider
from infrastructure.search.tavily_provider import TavilyProvider
from infrastructure.cache.redis_client import RedisClient
from infrastructure.db.database import AsyncSessionLocal
from infrastructure.db.postgres_repository import PostgresTaskRepository
from core.entities.report import Report, ReportSection, Citation
from core.entities.research_task import TaskStatus
from infrastructure.observability import (
    research_tasks_total,
    research_duration_seconds,
    active_research_tasks,
    AsyncTracingContext,
)

logger = structlog.get_logger()


def build_graph(llm, search, redis):
    """Build research graph with FAST execution for testing."""
    planner = PlannerAgent(llm, redis)
    searcher = SearchAgent(llm, redis, search)
    writer = WriterAgent(llm, redis)

    graph = StateGraph(ResearchState)
    graph.add_node("planner", planner.run)
    graph.add_node("search", searcher.run)
    graph.add_node("writer", writer.run)

    graph.set_entry_point("planner")
    
    # SIMPLIFIED FLOW: planner → search → writer (skip scraper, analyst, critic for speed)
    graph.add_edge("planner", "search")
    graph.add_edge("search", "writer")
    graph.add_edge("writer", END)

    return graph.compile()


async def run_graph(task_id: str):
    """Execute research graph with tracing and metrics."""
    redis = RedisClient()
    await redis.connect()

    llm = OllamaProvider(
        base_url=settings.OLLAMA_BASE_URL,
        default_model=settings.OLLAMA_DEFAULT_MODEL,
        fallback_model=settings.OLLAMA_FALLBACK_MODEL,
    )

    search = (
        TavilyProvider(api_key=settings.TAVILY_API_KEY)
        if settings.SEARCH_PROVIDER == "tavily" and settings.TAVILY_API_KEY
        else DuckDuckGoProvider()
    )

    async with AsyncSessionLocal() as session:
        repo = PostgresTaskRepository(session)
        task = await repo.get_task(UUID(task_id))
        if not task:
            logger.error("task_not_found", task_id=task_id)
            return

        task.start(model=settings.OLLAMA_DEFAULT_MODEL)
        await repo.update_task(task)
        await session.commit()

        # Track active tasks
        active_research_tasks.inc()
        
        try:
            async with AsyncTracingContext(
                "research_workflow",
                {"task_id": task_id, "query": task.query}
            ):
                graph = build_graph(llm, search, redis)
                initial_state: ResearchState = {
                    "task_id": task_id,
                    "query": task.query,
                    "depth": task.depth.value,
                    "model": settings.OLLAMA_DEFAULT_MODEL,
                }
                final_state = await graph.ainvoke(initial_state)

                # Persist report
                report_data = final_state.get("report_data", {})
                top_sources = final_state.get("top_sources", [])

                sections = [
                    ReportSection(
                        heading=s["heading"],
                        content=s["content"],
                        citations=[
                            Citation(
                                source_url=src["url"],
                                title=src.get("title", ""),
                                excerpt=src.get("analysis", {}).get("summary", ""),
                                credibility_score=src.get("credibility_score", 0),
                            )
                            for src in top_sources
                            if src["url"] in s.get("source_urls", [])
                        ],
                    )
                    for s in report_data.get("sections", [])
                ]

                report = Report(
                    task_id=task.id,
                    title=report_data.get("title", f"Research: {task.query}"),
                    summary=report_data.get("summary", ""),
                    sections=sections,
                )
                await repo.save_report(report)
                task.complete()
                await repo.update_task(task)
                await session.commit()
                
                # Record metrics
                research_tasks_total.labels(status="success").inc()
                logger.info("research_task_completed", task_id=task_id)

        except Exception as e:
            logger.error("graph_execution_failed", task_id=task_id, error=str(e))
            task.fail(str(e))
            await repo.update_task(task)
            await session.commit()
            
            # Record metrics
            research_tasks_total.labels(status="failed").inc()
            
        finally:
            active_research_tasks.dec()
            await redis.disconnect()
