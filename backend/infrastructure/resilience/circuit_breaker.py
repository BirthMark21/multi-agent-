"""Circuit breaker implementation for external service calls."""
import asyncio
from datetime import datetime, timedelta
from typing import Callable, Any, Optional
import structlog
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

from core.exceptions import LLMTimeoutException, LLMUnavailableException

logger = structlog.get_logger()


class CircuitBreakerOpen(Exception):
    """Circuit breaker is open, rejecting calls."""
    pass


class CircuitBreaker:
    """Circuit breaker pattern implementation."""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: int = 60,
        expected_exception: type = Exception,
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.state = "closed"  # closed, open, half_open
        
    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection."""
        
        # Check if circuit is open
        if self.state == "open":
            if self._should_attempt_reset():
                logger.info("circuit_breaker_half_open", func=func.__name__)
                self.state = "half_open"
            else:
                logger.warning("circuit_breaker_open", func=func.__name__)
                raise CircuitBreakerOpen(
                    f"Circuit breaker open for {func.__name__}. "
                    f"Retry after {self.recovery_timeout}s"
                )
        
        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except self.expected_exception as e:
            self._on_failure()
            raise
    
    def _on_success(self):
        """Reset circuit breaker on successful call."""
        if self.state == "half_open":
            logger.info("circuit_breaker_closed")
            self.state = "closed"
        self.failure_count = 0
        self.last_failure_time = None
    
    def _on_failure(self):
        """Track failure and potentially open circuit."""
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()
        
        if self.failure_count >= self.failure_threshold:
            logger.warning(
                "circuit_breaker_opened",
                failure_count=self.failure_count,
                threshold=self.failure_threshold
            )
            self.state = "open"
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset."""
        if not self.last_failure_time:
            return True
        
        elapsed = (datetime.utcnow() - self.last_failure_time).total_seconds()
        return elapsed >= self.recovery_timeout


class LLMCircuitBreaker:
    """Circuit breaker specifically for LLM calls."""
    
    def __init__(self):
        self.breaker = CircuitBreaker(
            failure_threshold=5,
            recovery_timeout=60,
            expected_exception=LLMUnavailableException
        )
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(LLMTimeoutException),
        before_sleep=before_sleep_log(logger, "warning"),
    )
    async def call_with_protection(self, func: Callable, *args, **kwargs) -> Any:
        """Call LLM with retry and circuit breaker protection."""
        return await self.breaker.call(func, *args, **kwargs)


class SearchCircuitBreaker:
    """Circuit breaker for search API calls."""
    
    def __init__(self):
        self.breaker = CircuitBreaker(
            failure_threshold=3,
            recovery_timeout=30,
            expected_exception=Exception
        )
    
    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=1, min=1, max=5),
        before_sleep=before_sleep_log(logger, "warning"),
    )
    async def call_with_protection(self, func: Callable, *args, **kwargs) -> Any:
        """Call search API with retry and circuit breaker protection."""
        return await self.breaker.call(func, *args, **kwargs)
