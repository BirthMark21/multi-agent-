from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, validator
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from infrastructure.db.database import get_db_session
from infrastructure.cache.redis_client import get_redis
from services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])
logger = structlog.get_logger()
security = HTTPBearer()


class RegisterRequest(BaseModel):
    email: str
    password: str

    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        return v


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: str
    email: str


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db_session)):
    """Register a new user"""
    try:
        svc = AuthService(db)
        user = await svc.register(body.email, body.password)
        logger.info("user_registered", email=body.email, user_id=str(user.id))
        return UserResponse(id=str(user.id), email=user.email)
    except ValueError as e:
        logger.warning("registration_failed", email=body.email, reason=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("registration_error", email=body.email, error=str(e))
        raise HTTPException(status_code=500, detail="Registration failed. Please try again.")


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db_session)):
    """Authenticate user and return tokens"""
    try:
        svc = AuthService(db)
        user = await svc.authenticate(body.email, body.password)
        
        if not user:
            logger.warning("login_failed", email=body.email)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        logger.info("user_logged_in", email=body.email, user_id=str(user.id))
        
        return TokenResponse(
            access_token=svc.create_access_token(user.id),
            refresh_token=svc.create_refresh_token(user.id),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("login_error", email=body.email, error=str(e))
        raise HTTPException(status_code=500, detail="Login failed. Please try again.")


@router.post("/logout")
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    redis = Depends(get_redis)
):
    """Logout user by blacklisting their token."""
    from infrastructure.cache.redis_client import get_redis
    
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token"
        )
    
    token = credentials.credentials
    
    # Blacklist token for remaining TTL (15 minutes for access tokens)
    await redis.setex(f"blacklist:{token}", 900, "1")
    
    logger.info("user_logged_out")
    return {"message": "Successfully logged out"}
