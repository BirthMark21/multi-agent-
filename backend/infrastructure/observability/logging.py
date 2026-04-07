"""Simplified logging configuration."""
import structlog
import logging
from config.settings import settings


def setup_structured_logging():
    """Configure simple logging without JSON spam."""
    
    # Configure structlog with minimal output
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer()  # Simple console output
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Configure standard logging - WARNING level to reduce noise
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.WARNING)  # Only show warnings and errors
    
    # Simple handler
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(levelname)s: %(message)s')
    handler.setFormatter(formatter)
    root_logger.addHandler(handler)
    
    return structlog.get_logger()


# Initialize logger
logger = setup_structured_logging()
