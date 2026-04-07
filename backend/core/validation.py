"""Input validation and sanitization utilities."""
import re
from typing import Optional
from pydantic import BaseModel, Field, validator
import bleach
import structlog

logger = structlog.get_logger()


class ResearchQueryRequest(BaseModel):
    """Validated research query request."""
    query: str = Field(..., min_length=3, max_length=500)
    depth: str = Field(default="standard", regex="^(quick|standard|comprehensive)$")
    
    @validator('query')
    def sanitize_query(cls, v):
        """Sanitize query to prevent injection attacks."""
        # Remove HTML/script tags
        v = bleach.clean(v, tags=[], strip=True)
        
        # Check for suspicious patterns
        suspicious_patterns = [
            r'<script',
            r'javascript:',
            r'onerror=',
            r'onclick=',
            r'eval\(',
            r'exec\(',
        ]
        
        for pattern in suspicious_patterns:
            if re.search(pattern, v, re.IGNORECASE):
                raise ValueError('Suspicious content detected in query')
        
        # Limit special characters (allow basic punctuation)
        if not re.match(r'^[a-zA-Z0-9\s\-\.\,\?\!\&\(\)]+$', v):
            raise ValueError('Invalid characters in query')
        
        logger.info("query_sanitized", original_length=len(v))
        return v.strip()


class ContentGenerationRequest(BaseModel):
    """Validated content generation request."""
    research_task_id: Optional[str] = None
    format: str = Field(..., regex="^(blog|social_twitter|social_linkedin|video_script|newsletter|podcast|presentation|landing_page|ad_copy)$")
    tone: str = Field(default="professional", regex="^(professional|casual|friendly|formal|technical|creative)$")
    target_length: Optional[int] = Field(None, ge=100, le=10000)
    keywords: Optional[list[str]] = Field(None, max_items=10)
    platform: Optional[str] = None
    
    @validator('keywords')
    def validate_keywords(cls, v):
        """Validate keywords."""
        if v:
            for keyword in v:
                if len(keyword) > 50:
                    raise ValueError('Keyword too long (max 50 chars)')
                if not re.match(r'^[a-zA-Z0-9\s\-]+$', keyword):
                    raise ValueError('Invalid characters in keyword')
        return v


class UpdateContentRequest(BaseModel):
    """Validated content update request."""
    title: Optional[str] = Field(None, min_length=3, max_length=200)
    content: Optional[str] = Field(None, min_length=10, max_length=50000)
    status: Optional[str] = Field(None, regex="^(draft|published|archived)$")
    tone: Optional[str] = Field(None, regex="^(professional|casual|friendly|formal|technical|creative)$")
    
    @validator('content')
    def sanitize_content(cls, v):
        """Sanitize content."""
        if v:
            # Allow basic markdown/HTML
            allowed_tags = ['p', 'br', 'strong', 'em', 'u', 'h1', 'h2', 'h3', 'ul', 'ol', 'li', 'a', 'code', 'pre']
            v = bleach.clean(v, tags=allowed_tags, strip=True)
        return v


def validate_user_id(user_id: str) -> bool:
    """Validate user_id format (UUID)."""
    uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    return bool(re.match(uuid_pattern, user_id, re.IGNORECASE))


def validate_content_id(content_id: str) -> bool:
    """Validate content_id format (UUID)."""
    return validate_user_id(content_id)
