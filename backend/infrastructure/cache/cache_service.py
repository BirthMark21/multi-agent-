"""Caching service with Redis backend."""
import json
import hashlib
from typing import Optional, Any, Callable
from datetime import timedelta
import structlog

from infrastructure.cache.redis_client import redis_client

logger = structlog.get_logger()


class CacheService:
    """Redis-backed caching service."""
    
    def __init__(self, default_ttl: int = 300):
        """
        Initialize cache service.
        
        Args:
            default_ttl: Default time-to-live in seconds (5 minutes)
        """
        self.default_ttl = default_ttl
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        try:
            value = await redis_client.get(key)
            if value:
                logger.info("cache_hit", key=key)
                return json.loads(value)
            logger.info("cache_miss", key=key)
            return None
        except Exception as e:
            logger.error("cache_get_error", key=key, error=str(e))
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache."""
        try:
            ttl = ttl or self.default_ttl
            await redis_client.setex(key, ttl, json.dumps(value))
            logger.info("cache_set", key=key, ttl=ttl)
            return True
        except Exception as e:
            logger.error("cache_set_error", key=key, error=str(e))
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete value from cache."""
        try:
            await redis_client.delete(key)
            logger.info("cache_delete", key=key)
            return True
        except Exception as e:
            logger.error("cache_delete_error", key=key, error=str(e))
            return False
    
    async def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching pattern."""
        try:
            keys = await redis_client.keys(pattern)
            if keys:
                await redis_client.delete(*keys)
                logger.info("cache_delete_pattern", pattern=pattern, count=len(keys))
                return len(keys)
            return 0
        except Exception as e:
            logger.error("cache_delete_pattern_error", pattern=pattern, error=str(e))
            return 0
    
    async def clear(self) -> bool:
        """Clear all cache."""
        try:
            await redis_client.flushdb()
            logger.info("cache_cleared")
            return True
        except Exception as e:
            logger.error("cache_clear_error", error=str(e))
            return False
    
    @staticmethod
    def make_key(*parts: str) -> str:
        """Create cache key from parts."""
        return ":".join(parts)
    
    @staticmethod
    def hash_prompt(prompt: str) -> str:
        """Hash prompt for caching LLM responses."""
        return hashlib.sha256(prompt.encode()).hexdigest()


class CachedQuery:
    """Decorator for caching query results."""
    
    def __init__(self, ttl: int = 300, key_prefix: str = "query"):
        self.ttl = ttl
        self.key_prefix = key_prefix
        self.cache = CacheService(ttl)
    
    def __call__(self, func: Callable) -> Callable:
        async def wrapper(*args, **kwargs):
            # Create cache key from function name and arguments
            cache_key = self._make_cache_key(func.__name__, args, kwargs)
            
            # Try to get from cache
            cached = await self.cache.get(cache_key)
            if cached is not None:
                return cached
            
            # Execute function
            result = await func(*args, **kwargs)
            
            # Store in cache
            await self.cache.set(cache_key, result, self.ttl)
            
            return result
        
        return wrapper
    
    def _make_cache_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """Create cache key from function and arguments."""
        # Convert args/kwargs to string for hashing
        key_parts = [self.key_prefix, func_name]
        
        # Add non-self arguments
        for arg in args[1:]:  # Skip 'self'
            if isinstance(arg, (str, int, float)):
                key_parts.append(str(arg))
        
        # Add kwargs
        for k, v in sorted(kwargs.items()):
            if isinstance(v, (str, int, float)):
                key_parts.append(f"{k}={v}")
        
        return ":".join(key_parts)


# Global cache service instance
cache_service = CacheService()
