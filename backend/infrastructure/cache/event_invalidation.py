"""Event-driven cache invalidation handlers."""
import structlog
from typing import Callable, Dict, Type

from core.events import (
    DomainEvent,
    TaskCompletedEvent,
    TaskFailedEvent,
    ReportCreatedEvent,
    ReportUpdatedEvent,
    ContentCreatedEvent,
    ContentPublishedEvent,
)
from infrastructure.cache.cache_service import cache_service

logger = structlog.get_logger()


class CacheInvalidationHandler:
    """Handles cache invalidation based on domain events."""
    
    def __init__(self):
        self.handlers: Dict[Type[DomainEvent], Callable] = {
            TaskCompletedEvent: self.on_task_completed,
            TaskFailedEvent: self.on_task_failed,
            ReportCreatedEvent: self.on_report_created,
            ReportUpdatedEvent: self.on_report_updated,
            ContentCreatedEvent: self.on_content_created,
            ContentPublishedEvent: self.on_content_published,
        }
    
    async def handle(self, event: DomainEvent):
        """Route event to appropriate handler."""
        handler = self.handlers.get(type(event))
        if handler:
            await handler(event)
        else:
            logger.debug("no_cache_invalidation_handler", event_type=type(event).__name__)
    
    async def on_task_completed(self, event: TaskCompletedEvent):
        """Invalidate task-related caches when task completes."""
        logger.info("invalidating_task_cache", task_id=str(event.task_id))
        
        # Invalidate specific task cache
        await cache_service.delete_pattern(f"task:{event.task_id}:*")
        
        # Invalidate user's task list cache
        await cache_service.delete_pattern(f"user:{event.user_id}:tasks*")
        
        # Invalidate task status cache
        await cache_service.delete(f"task:status:{event.task_id}")
    
    async def on_task_failed(self, event: TaskFailedEvent):
        """Invalidate task-related caches when task fails."""
        logger.info("invalidating_failed_task_cache", task_id=str(event.task_id))
        
        await cache_service.delete_pattern(f"task:{event.task_id}:*")
        await cache_service.delete_pattern(f"user:{event.user_id}:tasks*")
    
    async def on_report_created(self, event: ReportCreatedEvent):
        """Invalidate report caches when new report is created."""
        logger.info("invalidating_report_cache", report_id=str(event.report_id))
        
        # Invalidate report cache
        await cache_service.delete_pattern(f"report:{event.task_id}*")
        
        # Invalidate user's report list
        await cache_service.delete_pattern(f"user:{event.user_id}:reports*")
    
    async def on_report_updated(self, event: ReportUpdatedEvent):
        """Invalidate report caches when report is updated."""
        logger.info("invalidating_updated_report_cache", report_id=str(event.report_id))
        
        await cache_service.delete_pattern(f"report:{event.task_id}*")
        await cache_service.delete_pattern(f"user:{event.user_id}:reports*")
    
    async def on_content_created(self, event: ContentCreatedEvent):
        """Invalidate content caches when new content is created."""
        logger.info("invalidating_content_cache", content_id=str(event.content_id))
        
        await cache_service.delete_pattern(f"content:{event.content_id}*")
        await cache_service.delete_pattern(f"user:{event.user_id}:content*")
    
    async def on_content_published(self, event: ContentPublishedEvent):
        """Invalidate content caches when content is published."""
        logger.info("invalidating_published_content_cache", content_id=str(event.content_id))
        
        await cache_service.delete_pattern(f"content:{event.content_id}*")
        await cache_service.delete_pattern(f"user:{event.user_id}:analytics*")


# Global handler instance
cache_invalidation_handler = CacheInvalidationHandler()
