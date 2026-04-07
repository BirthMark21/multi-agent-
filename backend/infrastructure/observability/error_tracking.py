"""Error tracking with Sentry integration."""
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from sentry_sdk.integrations.redis import RedisIntegration
from sentry_sdk.integrations.celery import CeleryIntegration
from config.settings import settings
import structlog

logger = structlog.get_logger()


def setup_error_tracking():
    """Initialize Sentry for error tracking."""
    if not settings.SENTRY_DSN:
        logger.info("sentry_disabled", reason="SENTRY_DSN not configured")
        return
    
    try:
        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            environment=settings.ENVIRONMENT,
            release=settings.APP_VERSION,
            integrations=[
                FastApiIntegration(),
                SqlalchemyIntegration(),
                RedisIntegration(),
                CeleryIntegration(),
            ],
            traces_sample_rate=0.1,  # 10% of requests
            profiles_sample_rate=0.1,  # 10% profiling
            attach_stacktrace=True,
            send_default_pii=False,  # Don't send PII
        )
        
        logger.info("sentry_initialized", environment=settings.ENVIRONMENT)
        
    except Exception as e:
        logger.error("sentry_initialization_failed", error=str(e))


def capture_exception(exception: Exception, context: dict = None):
    """Capture exception with context."""
    if context:
        with sentry_sdk.push_scope() as scope:
            for key, value in context.items():
                scope.set_context(key, value)
            sentry_sdk.capture_exception(exception)
    else:
        sentry_sdk.capture_exception(exception)


def capture_message(message: str, level: str = "info", context: dict = None):
    """Capture message with context."""
    if context:
        with sentry_sdk.push_scope() as scope:
            for key, value in context.items():
                scope.set_context(key, value)
            sentry_sdk.capture_message(message, level=level)
    else:
        sentry_sdk.capture_message(message, level=level)


def set_user_context(user_id: str, email: str = None, username: str = None):
    """Set user context for error tracking."""
    sentry_sdk.set_user({
        "id": user_id,
        "email": email,
        "username": username,
    })


def clear_user_context():
    """Clear user context."""
    sentry_sdk.set_user(None)
