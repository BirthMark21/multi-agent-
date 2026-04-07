"""User isolation middleware to ensure users can only access their own data."""
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
import structlog

from core.exceptions import AuthorizationException

logger = structlog.get_logger()


async def user_isolation_middleware(request: Request, call_next):
    """
    Middleware to enforce user isolation.
    Ensures users can only access their own resources.
    """
    
    # Skip for public endpoints
    public_paths = {
        "/api/v1/auth/login",
        "/api/v1/auth/register",
        "/api/v1/system/health",
        "/health",
        "/docs",
        "/openapi.json",
        "/redoc",
    }
    
    if request.url.path in public_paths or request.method == "OPTIONS":
        return await call_next(request)
    
    # Get user_id from request state (set by auth middleware)
    user_id = getattr(request.state, "user_id", None)
    
    if not user_id:
        logger.warning("user_isolation_no_user_id", path=request.url.path)
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "User not authenticated"}
        )
    
    # Store user_id in request state for route handlers
    request.state.user_id = user_id
    
    try:
        response = await call_next(request)
        return response
    except AuthorizationException as e:
        logger.warning(
            "authorization_denied",
            user_id=user_id,
            path=request.url.path,
            error=str(e)
        )
        raise e.to_http_exception()
    except Exception as e:
        logger.error(
            "user_isolation_error",
            user_id=user_id,
            path=request.url.path,
            error=str(e)
        )
        raise
