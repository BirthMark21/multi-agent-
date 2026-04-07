"""Simple in-memory event bus for domain events."""
import asyncio
from typing import Callable, Dict, List, Type
import structlog

from core.events import DomainEvent

logger = structlog.get_logger()


class EventBus:
    """Simple event bus for publishing and subscribing to domain events."""
    
    def __init__(self):
        self.subscribers: Dict[Type[DomainEvent], List[Callable]] = {}
    
    def subscribe(self, event_type: Type[DomainEvent], handler: Callable):
        """Subscribe a handler to an event type."""
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []
        self.subscribers[event_type].append(handler)
        logger.info(
            "event_handler_subscribed",
            event_type=event_type.__name__,
            handler=handler.__name__
        )
    
    async def publish(self, event: DomainEvent):
        """Publish an event to all subscribers."""
        event_type = type(event)
        handlers = self.subscribers.get(event_type, [])
        
        if not handlers:
            logger.debug("no_subscribers", event_type=event_type.__name__)
            return
        
        logger.info(
            "publishing_event",
            event_type=event_type.__name__,
            handler_count=len(handlers)
        )
        
        # Execute all handlers concurrently
        tasks = [self._safe_handle(handler, event) for handler in handlers]
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _safe_handle(self, handler: Callable, event: DomainEvent):
        """Execute handler with error handling."""
        try:
            if asyncio.iscoroutinefunction(handler):
                await handler(event)
            else:
                handler(event)
        except Exception as e:
            logger.error(
                "event_handler_failed",
                handler=handler.__name__,
                event_type=type(event).__name__,
                error=str(e)
            )


# Global event bus instance
event_bus = EventBus()
