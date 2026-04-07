"""Security utilities for JWT and authentication."""
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
import structlog

from config.settings import settings

logger = structlog.get_logger()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class TokenError(Exception):
    """Token validation error"""
    pass


def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(user_id: str, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token with signature verification."""
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    payload = {
        "sub": user_id,
        "iat": datetime.utcnow(),
        "exp": expire,
        "type": "access"
    }
    
    encoded_jwt = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt


def create_refresh_token(user_id: str) -> str:
    """Create JWT refresh token."""
    expire = datetime.utcnow() + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    
    payload = {
        "sub": user_id,
        "iat": datetime.utcnow(),
        "exp": expire,
        "type": "refresh"
    }
    
    encoded_jwt = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt


def verify_token(token: str, token_type: str = "access") -> str:
    """
    Verify JWT token signature and return user_id.
    
    Args:
        token: JWT token string
        token_type: "access" or "refresh"
    
    Returns:
        user_id if valid
    
    Raises:
        TokenError if invalid
    """
    try:
        # Remove "Bearer " prefix if present
        if token.startswith("Bearer "):
            token = token[7:]
        
        # Decode and verify signature
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        
        user_id: str = payload.get("sub")
        token_type_claim: str = payload.get("type", "access")
        
        if not user_id:
            raise TokenError("Token missing user_id")
        
        if token_type_claim != token_type:
            raise TokenError(f"Invalid token type. Expected {token_type}, got {token_type_claim}")
        
        logger.info("token_verified", user_id=user_id, token_type=token_type)
        return user_id
        
    except JWTError as e:
        logger.warning("token_verification_failed", error=str(e))
        raise TokenError(f"Invalid token: {str(e)}")
    except Exception as e:
        logger.error("token_verification_error", error=str(e))
        raise TokenError(f"Token verification error: {str(e)}")
