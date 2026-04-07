"""Cache invalidation strategies and event-driven invalidation."""
from typing import List, Optional
from enum import Enum
import structlog

from infrastructure.cache.cache_service import cache_service
from infrastructure.cache.redis_client import redis_client

logger = structlog.get_logger()


class InvalidationEvent(Enum):
    """Cache invalidation event types."""
    CONTENT_UPDATED = "content_updated"
    CONTENT_DELETED = "content_deleted"
    CONTENT_PUBLISHED = "content_published"
    REPORT_GENERATED = "report_generated"
    ANALYTICS_UPDATED = "analytics_updated"
    USER_UPDATED = "user_updated"


class CacheInvalidator:
    """Manages cache invalidation strategies."""
    
    async def invalidate_content(self, content_id: str, user_id: str):
        """Invalidate content-related caches."""
        keys_to_delete = [
            f"content:{content_id}",
            f"content_analytics:{content_id}",
            f"content_seo:{content_id}",
            f"user_content_list:{user_id}",
            f"user_analytics:{user_id}",
        ]
        
        for key in keys_to_delete:
            await cache_service.delete(key)
        
        logger.info("content_cache_invalidated", content_id=content_id, user_id=user_id)
    
    async def invalidate_user(self, user_id: str):
        """Invalidate all user-related caches."""
        # Delete all user-specific caches
        await cache_service.delete_pattern(f"user:{user_id}:*")
        await cache_service.delete_pattern(f"user_content_list:{user_id}:*")
        await cache_service.delete_pattern(f"user_analytics:{user_id}:*")
        
        logger.info("user_cache_invalidated", user_id=user_id)
    
    async def invalidate_report(self, report_id: str):
        """Invalidate report-related caches."""
        keys_to_delete = [
            f"report:{report_id}",
            f"report_sections:{report_id}",
        ]
        
        for key in keys_to_delete:
            await cache_service.delete(key)
        
        logger.info("report_cache_invalidated", report_id=report_id)
    
    async def publish_invalidation_event(
        self,
        event_type: InvalidationEvent,
        resource_id: str,
        user_id: Optional[str] = None
    ):
        """Publish cache invalidation event for distributed systems."""
        event_data = {
            "event_type": event_type.value,
            "resource_id": resource_id,
            "user_id": user_id,
        }
        
        # Publish to Redis pub/sub for other instances
        await redis_client.publish(
            "cache:invalidation",
            str(event_data)
        )
        
        logger.info(
            "invalidation_event_published",
            event_type=event_type.value,
            resource_id=resource_id
        )
    
    async def handle_invalidation_event(self, event_data: dict):
        """Handle cache invalidation event from pub/sub."""
        event_type = event_data.get("event_type")
        resource_id = event_data.get("resource_id")
        user_id = event_data.get("user_id")
        
        try:
            if event_type == InvalidationEvent.CONTENT_UPDATED.value:
                await self.invalidate_content(resource_id, user_id)
            elif event_type == InvalidationEvent.CONTENT_DELETED.value:
                await self.invalidate_content(resource_id, user_id)
            elif event_type == InvalidationEvent.USER_UPDATED.value:
                await self.invalidate_user(resource_id)
            elif event_type == InvalidationEvent.REPORT_GENERATED.value:
                await self.invalidate_report(resource_id)
            
            logger.info("invalidation_event_handled", event_type=event_type)
        except Exception as e:
            logger.error("invalidation_event_handling_failed", error=str(e))


# Global invalidator instance
cache_invalidator = CacheInvalidator()
