import asyncio
import json
from fastapi import WebSocket
from infrastructure.cache.redis_client import RedisClient


class StreamService:
    def __init__(self, redis: RedisClient):
        self.redis = redis

    async def stream_to_websocket(self, task_id: str, websocket: WebSocket):
        """Subscribe to Redis pub/sub and forward messages to WebSocket."""
        pubsub = await self.redis.subscribe(f"research:{task_id}")
        try:
            async for message in pubsub.listen():
                if message["type"] == "message":
                    await websocket.send_text(message["data"])
        except Exception:
            pass
        finally:
            await pubsub.unsubscribe(f"research:{task_id}")
