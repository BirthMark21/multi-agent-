"""Custom exception hierarchy for the application."""
from typing import Optional, Dict, Any
from fastapi import HTTPException, status
import structlog

logger = structlog.get_logger()


class ResearchException(Exception):
    """Base exception for research domain."""
    
    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_ERROR",
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)
    
    def to_http_exception(self) -> HTTPException:
        """Convert to FastAPI HTTPException."""
        return HTTPException(
            status_code=self.status_code,
            detail={
                "error": self.code,
                "message": self.message,
                "details": self.details
            }
        )


class LLMException(ResearchException):
    """LLM-specific errors."""
    
    def __init__(self, message: str, code: str = "LLM_ERROR", details: Optional[Dict] = None):
        super().__init__(
            message=message,
            code=code,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            details=details
        )
        logger.error("llm_error", code=code, message=message, details=details)


class LLMTimeoutException(LLMException):
    """LLM timeout error."""
    
    def __init__(self, timeout_seconds: int):
        super().__init__(
            message=f"LLM request timed out after {timeout_seconds}s",
            code="LLM_TIMEOUT",
            details={"timeout_seconds": timeout_seconds}
        )


class LLMUnavailableException(LLMException):
    """LLM service unavailable."""
    
    def __init__(self, message: str = "LLM service is currently unavailable"):
        super().__init__(
            message=message,
            code="LLM_UNAVAILABLE"
        )


class SearchException(ResearchException):
    """Search provider errors."""
    
    def __init__(self, message: str, code: str = "SEARCH_ERROR", details: Optional[Dict] = None):
        super().__init__(
            message=message,
            code=code,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            details=details
        )
        logger.error("search_error", code=code, message=message, details=details)


class DatabaseException(ResearchException):
    """Database errors."""
    
    def __init__(self, message: str, code: str = "DATABASE_ERROR", details: Optional[Dict] = None):
        super().__init__(
            message=message,
            code=code,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=details
        )
        logger.error("database_error", code=code, message=message, details=details)


class ValidationException(ResearchException):
    """Input validation errors."""
    
    def __init__(self, message: str, field: Optional[str] = None, details: Optional[Dict] = None):
        details = details or {}
        if field:
            details["field"] = field
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details=details
        )
        logger.warning("validation_error", message=message, field=field)


class AuthenticationException(ResearchException):
    """Authentication errors."""
    
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(
            message=message,
            code="AUTHENTICATION_ERROR",
            status_code=status.HTTP_401_UNAUTHORIZED
        )
        logger.warning("authentication_error", message=message)


class AuthorizationException(ResearchException):
    """Authorization errors."""
    
    def __init__(self, message: str = "Access denied"):
        super().__init__(
            message=message,
            code="AUTHORIZATION_ERROR",
            status_code=status.HTTP_403_FORBIDDEN
        )
        logger.warning("authorization_error", message=message)


class ResourceNotFoundException(ResearchException):
    """Resource not found errors."""
    
    def __init__(self, resource_type: str, resource_id: str):
        super().__init__(
            message=f"{resource_type} not found",
            code="RESOURCE_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"resource_type": resource_type, "resource_id": resource_id}
        )
        logger.warning("resource_not_found", resource_type=resource_type, resource_id=resource_id)


class RateLimitException(ResearchException):
    """Rate limit exceeded."""
    
    def __init__(self, retry_after: int = 60):
        super().__init__(
            message="Rate limit exceeded. Please try again later.",
            code="RATE_LIMIT_EXCEEDED",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details={"retry_after": retry_after}
        )
        logger.warning("rate_limit_exceeded", retry_after=retry_after)
