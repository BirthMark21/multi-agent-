from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
import structlog

from core.security import verify_token, TokenError

logger = structlog.get_logger()

# Paths that don't require authentication
PUBLIC_PATHS = {
    "/api/v1/auth/login",
    "/api/v1/auth/register",
    "/api/v1/system/health",
    "/health",
    "/docs",
    "/openapi.json",
    "/redoc",
}


async def auth_middleware(request: Request, call_next):
    """Authentication middleware with JWT signature verification."""
    
    # Allow public paths
    if request.url.path in PUBLIC_PATHS or request.method == "OPTIONS":
        return await call_next(request)

    # Check for Authorization header
    auth_header = request.headers.get("Authorization", "")
    
    if not auth_header:
        logger.warning("missing_auth_header", path=request.url.path)
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "Missing authentication token"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not auth_header.startswith("Bearer "):
        logger.warning("invalid_auth_format", path=request.url.path)
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "Invalid authentication token format"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    try:
        # Verify token signature
        token = auth_header[7:]  # Remove "Bearer " prefix
        user_id = verify_token(token, token_type="access")
        
        # Store user_id in request state for use in route handlers
        request.state.user_id = user_id
        
        response = await call_next(request)
        return response
        
    except TokenError as e:
        logger.warning("token_verification_failed", error=str(e), path=request.url.path)
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": str(e)},
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        logger.error("auth_middleware_error", error=str(e), path=request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"},
        )
