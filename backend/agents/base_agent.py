import time
from abc import ABC, abstractmethod
from uuid import UUID

import structlog

from core.interfaces.llm_provider import LLMProvider
from infrastructure.cache.redis_client import RedisClient

logger = structlog.get_logger()


class BaseAgent(ABC):
    name: str = "base"

    def __init__(self, llm: LLMProvider, redis: RedisClient):
        self.llm = llm
        self.redis = redis

    async def run(self, state: dict) -> dict:
        task_id = state.get("task_id")
        start = time.monotonic()
        await self._publish_progress(task_id, f"{self.name} started")
        try:
            result = await self.execute(state)
            duration_ms = int((time.monotonic() - start) * 1000)
            await self._publish_progress(task_id, f"{self.name} completed in {duration_ms}ms")
            logger.info("agent_completed", agent=self.name, task_id=task_id, duration_ms=duration_ms)
            return result
        except Exception as e:
            logger.error("agent_failed", agent=self.name, task_id=task_id, error=str(e))
            await self._publish_progress(task_id, f"{self.name} failed: {e}")
            raise

    @abstractmethod
    async def execute(self, state: dict) -> dict:
        ...

    async def _publish_progress(self, task_id: str, message: str):
        import json
        payload = json.dumps({"agent": self.name, "message": message})
        await self.redis.publish(f"research:{task_id}", payload)

    async def _is_cancelled(self, task_id: str) -> bool:
        return await self.redis.get(f"cancel:{task_id}") == "1"
