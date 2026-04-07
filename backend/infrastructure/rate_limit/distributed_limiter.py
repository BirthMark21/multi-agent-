"""Distributed rate limiter using Redis."""
import time
from typing import Optional
import structlog

from infrastructure.cache.redis_client import redis_client
from core.exceptions import RateLimitException

logger = structlog.get_logger()


class DistributedRateLimiter:
    """Redis-backed distributed rate limiter using sliding window."""
    
    def __init__(self, redis_db: int = 3):
        self.redis_db = redis_db
    
    async def is_allowed(
        self,
        key: str,
        limit: int = 60,
        window_seconds: int = 60
    ) -> bool:
        """
        Check if request is allowed under rate limit.
        
        Args:
            key: Rate limit key (e.g., "user:123", "ip:192.168.1.1")
            limit: Max requests allowed
            window_seconds: Time window in seconds
        
        Returns:
            True if allowed, False if rate limited
        """
        try:
            now = time.time()
            window_start = now - window_seconds
            
            # Get all timestamps in the window
            timestamps = await redis_client.zrange(
                f"rate_limit:{key}",
                0,
                -1,
                withscores=True
            )
            
            # Remove old timestamps outside the window
            if timestamps:
                old_timestamps = [ts for ts, score in timestamps if score < window_start]
                if old_timestamps:
                    await redis_client.zremrangebyscore(
                        f"rate_limit:{key}",
                        0,
                        window_start
                    )
            
            # Count requests in current window
            count = await redis_client.zcard(f"rate_limit:{key}")
            
            if count >= limit:
                logger.warning(
                    "rate_limit_exceeded",
                    key=key,
                    limit=limit,
                    current=count
                )
                return False
            
            # Add current request
            await redis_client.zadd(f"rate_limit:{key}", {str(now): now})
            
            # Set expiration
            await redis_client.expire(f"rate_limit:{key}", window_seconds + 1)
            
            logger.info(
                "rate_limit_allowed",
                key=key,
                current=count + 1,
                limit=limit
            )
            return True
            
        except Exception as e:
            logger.error("rate_limit_error", key=key, error=str(e))
            # Fail open - allow request if Redis is down
            return True
    
    async def check_limit(
        self,
        key: str,
        limit: int = 60,
        window_seconds: int = 60
    ) -> None:
        """
        Check rate limit and raise exception if exceeded.
        
        Raises:
            RateLimitException if rate limited
        """
        if not await self.is_allowed(key, limit, window_seconds):
            raise RateLimitException(retry_after=window_seconds)


class RateLimitConfig:
    """Rate limit configurations for different endpoints."""
    
    # Global limits
    GLOBAL_LIMIT = 1000  # requests per minute
    
    # Per-user limits
    USER_RESEARCH_LIMIT = 10  # research tasks per minute
    USER_CONTENT_LIMIT = 20  # content generation per minute
    USER_PUBLISH_LIMIT = 5  # publish operations per minute
    
    # Per-IP limits (for unauthenticated endpoints)
    IP_LOGIN_LIMIT = 5  # login attempts per minute
    IP_REGISTER_LIMIT = 3  # registration attempts per minute
    
    # Endpoint-specific limits
    LIMITS = {
        "/api/v1/research/start": {"limit": 10, "window": 60},
        "/api/v1/content": {"limit": 20, "window": 60},
        "/api/v1/publish": {"limit": 5, "window": 60},
        "/api/v1/auth/login": {"limit": 5, "window": 60},
        "/api/v1/auth/register": {"limit": 3, "window": 60},
    }


# Global rate limiter instance
rate_limiter = DistributedRateLimiter()
