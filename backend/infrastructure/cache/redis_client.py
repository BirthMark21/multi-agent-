from typing import Optional
import redis.asyncio as aioredis
from config.settings import settings


class MockRedisClient:
    """Mock Redis client for testing without Redis server."""
    
    def __init__(self):
        self._data = {}
    
    async def connect(self):
        pass
    
    async def disconnect(self):
        pass
    
    async def get(self, key: str) -> Optional[str]:
        return self._data.get(key)
    
    async def set(self, key: str, value: str, ex: Optional[int] = None):
        self._data[key] = value
    
    async def delete(self, key: str):
        self._data.pop(key, None)
    
    async def publish(self, channel: str, message: str):
        pass  # No-op for mock
    
    async def subscribe(self, channel: str):
        return None  # No-op for mock


class RedisClient:
    def __init__(self):
        self._client: Optional[aioredis.Redis] = None

    async def connect(self):
        self._client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)

    async def disconnect(self):
        if self._client:
            await self._client.aclose()

    async def get(self, key: str) -> Optional[str]:
        return await self._client.get(key)

    async def set(self, key: str, value: str, ex: Optional[int] = None):
        await self._client.set(key, value, ex=ex)

    async def delete(self, key: str):
        await self._client.delete(key)

    async def publish(self, channel: str, message: str):
        await self._client.publish(channel, message)

    async def subscribe(self, channel: str):
        pubsub = self._client.pubsub()
        await pubsub.subscribe(channel)
        return pubsub


# TEMPORARY: Use mock Redis for testing without Redis server
# TODO: Switch back to real RedisClient after Redis is set up
redis_client = MockRedisClient()


async def get_redis():
    return redis_client
