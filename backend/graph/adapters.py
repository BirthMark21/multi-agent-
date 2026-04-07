"""Adapters for integrating framework-agnostic agents with LangGraph."""
import time
import structlog
from typing import Callable

from core.interfaces.agent import Agent, AgentContext, AgentResult
from graph.state import ResearchState
from infrastructure.cache.redis_client import RedisClient

logger = structlog.get_logger()


class LangGraphAgentAdapter:
    """Adapter that wraps Agent interface for LangGraph compatibility."""
    
    def __init__(self, agent: Agent, redis: RedisClient):
        self.agent = agent
        self.redis = redis
    
    async def run(self, state: ResearchState) -> ResearchState:
        """
        LangGraph-compatible run method.
        Converts LangGraph state to AgentContext, executes agent, converts result back.
        """
        task_id = state.get("task_id", "")
        start = time.monotonic()
        
        await self._publish_progress(task_id, f"{self.agent.name} started")
        
        try:
            # Convert LangGraph state to AgentContext
            context = self._state_to_context(state)
            
            # Execute agent
            result = await self.agent.execute(context)
            
            # Handle errors
            if result.error:
                logger.error(
                    "agent_failed",
                    agent=self.agent.name,
                    task_id=task_id,
                    error=result.error
                )
                await self._publish_progress(task_id, f"{self.agent.name} failed: {result.error}")
                return {**state, "error": result.error}
            
            # Convert result back to LangGraph state
            duration_ms = int((time.monotonic() - start) * 1000)
            await self._publish_progress(
                task_id,
                f"{self.agent.name} completed in {duration_ms}ms"
            )
            logger.info(
                "agent_completed",
                agent=self.agent.name,
                task_id=task_id,
                duration_ms=duration_ms
            )
            
            return self._result_to_state(result, state)
            
        except Exception as e:
            logger.error(
                "agent_exception",
                agent=self.agent.name,
                task_id=task_id,
                error=str(e)
            )
            await self._publish_progress(task_id, f"{self.agent.name} exception: {e}")
            raise
    
    def _state_to_context(self, state: ResearchState) -> AgentContext:
        """Convert LangGraph state to AgentContext."""
        return AgentContext(
            task_id=state.get("task_id", ""),
            query=state.get("query", ""),
            depth=state.get("depth", "quick"),
            model=state.get("model", ""),
            data=dict(state)  # Pass entire state as data
        )
    
    def _result_to_state(self, result: AgentResult, original_state: ResearchState) -> ResearchState:
        """Convert AgentResult back to LangGraph state."""
        return {**original_state, **result.data}
    
    async def _publish_progress(self, task_id: str, message: str):
        """Publish progress update to Redis."""
        import json
        payload = json.dumps({"agent": self.agent.name, "message": message})
        await self.redis.publish(f"research:{task_id}", payload)
