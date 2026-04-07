"""Metrics collection for monitoring."""
from prometheus_client import Counter, Histogram, Gauge, Summary
import time
from functools import wraps
import structlog

logger = structlog.get_logger()

# ── Research Task Metrics ────────────────────────────────────────────────────

research_tasks_total = Counter(
    'research_tasks_total',
    'Total research tasks',
    ['status']  # success, failed, cancelled
)

research_duration_seconds = Histogram(
    'research_duration_seconds',
    'Research task duration in seconds',
    buckets=(1, 5, 10, 30, 60, 300, 600)
)

active_research_tasks = Gauge(
    'active_research_tasks',
    'Currently running research tasks'
)

# ── Content Generation Metrics ───────────────────────────────────────────────

content_generated_total = Counter(
    'content_generated_total',
    'Total content pieces generated',
    ['format', 'status']  # format: blog, social, video, etc.
)

content_generation_duration = Histogram(
    'content_generation_duration_seconds',
    'Content generation duration',
    buckets=(1, 5, 10, 30, 60, 300)
)

# ── LLM Metrics ──────────────────────────────────────────────────────────────

llm_calls_total = Counter(
    'llm_calls_total',
    'Total LLM API calls',
    ['model', 'status']  # status: success, timeout, error
)

llm_call_duration = Histogram(
    'llm_call_duration_seconds',
    'LLM call duration',
    buckets=(0.1, 0.5, 1, 2, 5, 10, 30)
)

llm_tokens_used = Counter(
    'llm_tokens_used_total',
    'Total tokens used',
    ['model']
)

# ── Cache Metrics ────────────────────────────────────────────────────────────

cache_hits_total = Counter(
    'cache_hits_total',
    'Total cache hits',
    ['cache_type']  # query, llm, session
)

cache_misses_total = Counter(
    'cache_misses_total',
    'Total cache misses',
    ['cache_type']
)

cache_size_bytes = Gauge(
    'cache_size_bytes',
    'Cache size in bytes',
    ['cache_type']
)

# ── Database Metrics ─────────────────────────────────────────────────────────

db_query_duration = Histogram(
    'db_query_duration_seconds',
    'Database query duration',
    buckets=(0.01, 0.05, 0.1, 0.5, 1, 5)
)

db_connection_pool_size = Gauge(
    'db_connection_pool_size',
    'Database connection pool size'
)

db_active_connections = Gauge(
    'db_active_connections',
    'Active database connections'
)

# ── API Metrics ──────────────────────────────────────────────────────────────

api_requests_total = Counter(
    'api_requests_total',
    'Total API requests',
    ['method', 'endpoint', 'status']
)

api_request_duration = Histogram(
    'api_request_duration_seconds',
    'API request duration',
    buckets=(0.01, 0.05, 0.1, 0.5, 1, 5)
)

api_errors_total = Counter(
    'api_errors_total',
    'Total API errors',
    ['endpoint', 'error_type']
)

# ── Rate Limit Metrics ───────────────────────────────────────────────────────

rate_limit_exceeded_total = Counter(
    'rate_limit_exceeded_total',
    'Total rate limit violations',
    ['endpoint', 'user_id']
)


# ── Decorator for automatic metrics ──────────────────────────────────────────

def track_metrics(operation_name: str, labels: dict = None):
    """Decorator to track operation metrics."""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                
                logger.info(
                    f"{operation_name}_completed",
                    duration_seconds=duration,
                    **(labels or {})
                )
                
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"{operation_name}_failed",
                    duration_seconds=duration,
                    error=str(e),
                    **(labels or {})
                )
                raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                
                logger.info(
                    f"{operation_name}_completed",
                    duration_seconds=duration,
                    **(labels or {})
                )
                
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"{operation_name}_failed",
                    duration_seconds=duration,
                    error=str(e),
                    **(labels or {})
                )
                raise
        
        # Return appropriate wrapper
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator
