from functools import lru_cache
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import settings
from infrastructure.db.database import get_db_session
from infrastructure.cache.redis_client import get_redis
from core.interfaces.llm_provider import LLMProvider
from core.interfaces.search_provider import SearchProvider
from infrastructure.llm.ollama_provider import OllamaProvider
from infrastructure.search.duckduckgo_provider import DuckDuckGoProvider
from infrastructure.search.tavily_provider import TavilyProvider
from services.auth_service import AuthService

security = HTTPBearer(auto_error=False)  # Make auth optional for testing


@lru_cache()
def get_llm_provider() -> LLMProvider:
    if settings.LLM_PROVIDER == "deepseek":
        from infrastructure.llm.deepseek_provider import DeepSeekProvider
        return DeepSeekProvider(
            api_key=settings.DEEPSEEK_API_KEY,
            model=settings.DEEPSEEK_MODEL,
        )
    elif settings.LLM_PROVIDER == "kimai":
        from infrastructure.llm.kimai_provider import KimAIProvider
        return KimAIProvider(
            api_key=settings.KIMAI_API_KEY,
            model=settings.KIMAI_MODEL,
        )
    elif settings.LLM_PROVIDER == "openrouter":
        from infrastructure.llm.openrouter_provider import OpenRouterProvider
        return OpenRouterProvider(
            api_key=settings.OPENROUTER_API_KEY,
            model=settings.OPENROUTER_MODEL,
        )
    else:
        # Fallback to Ollama
        return OllamaProvider(
            base_url=settings.OLLAMA_BASE_URL,
            default_model=settings.OLLAMA_DEFAULT_MODEL,
            fallback_model=settings.OLLAMA_FALLBACK_MODEL,
        )


@lru_cache()
def get_search_provider() -> SearchProvider:
    if settings.SEARCH_PROVIDER == "tavily" and settings.TAVILY_API_KEY:
        return TavilyProvider(api_key=settings.TAVILY_API_KEY)
    return DuckDuckGoProvider()


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db_session),
    redis = Depends(get_redis),
):
    """Get current authenticated user with token verification and blacklist check."""
    from infrastructure.db.models import UserModel
    from sqlalchemy import select
    from core.security import verify_token, TokenError
    from uuid import UUID
    
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    
    # Check token blacklist (for logout functionality)
    is_blacklisted = await redis.get(f"blacklist:{token}")
    if is_blacklisted:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify token signature and expiry
    try:
        user_id_str = verify_token(token, token_type="access")
        user_id = UUID(user_id_str)
    except TokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Load user from database
    result = await db.execute(
        select(UserModel).where(UserModel.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )
    
    return user
