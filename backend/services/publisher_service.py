import httpx
import structlog
from typing import Dict, Optional
from config.settings import settings

logger = structlog.get_logger()


class PublisherService:
    """Multi-platform content publishing."""
    
    async def publish_to_wordpress(
        self,
        title: str,
        content: str,
        status: str = "draft",
        featured_image_url: Optional[str] = None,
    ) -> Dict:
        """Publish to WordPress via REST API."""
        if not settings.WORDPRESS_URL:
            raise ValueError("WordPress URL not configured")
        
        try:
            async with httpx.AsyncClient() as client:
                auth = (settings.WORDPRESS_USERNAME, settings.WORDPRESS_PASSWORD)
                
                payload = {
                    "title": title,
                    "content": content,
                    "status": status,
                }
                
                if featured_image_url:
                    payload["featured_media"] = featured_image_url
                
                response = await client.post(
                    f"{settings.WORDPRESS_URL}/wp-json/wp/v2/posts",
                    json=payload,
                    auth=auth,
                )
                
                if response.status_code in [200, 201]:
                    data = response.json()
                    return {
                        "success": True,
                        "external_id": str(data["id"]),
                        "url": data["link"],
                    }
                else:
                    return {
                        "success": False,
                        "error": f"Status {response.status_code}: {response.text}",
                    }
        except Exception as e:
            logger.error("wordpress_publish_failed", error=str(e))
            return {"success": False, "error": str(e)}
    
    async def publish_to_medium(
        self,
        title: str,
        content: str,
        tags: list = None,
        publish_status: str = "draft",
    ) -> Dict:
        """Publish to Medium via API."""
        if not settings.MEDIUM_TOKEN:
            raise ValueError("Medium token not configured")
        
        try:
            async with httpx.AsyncClient() as client:
                # Get user ID
                headers = {"Authorization": f"Bearer {settings.MEDIUM_TOKEN}"}
                user_response = await client.get(
                    "https://api.medium.com/v1/me",
                    headers=headers,
                )
                user_id = user_response.json()["data"]["id"]
                
                # Publish post
                payload = {
                    "title": title,
                    "contentFormat": "markdown",
                    "content": content,
                    "publishStatus": publish_status,
                    "tags": tags or [],
                }
                
                response = await client.post(
                    f"https://api.medium.com/v1/users/{user_id}/posts",
                    json=payload,
                    headers=headers,
                )
                
                if response.status_code in [200, 201]:
                    data = response.json()["data"]
                    return {
                        "success": True,
                        "external_id": data["id"],
                        "url": data["url"],
                    }
                else:
                    return {
                        "success": False,
                        "error": f"Status {response.status_code}: {response.text}",
                    }
        except Exception as e:
            logger.error("medium_publish_failed", error=str(e))
            return {"success": False, "error": str(e)}
    
    async def publish_to_ghost(
        self,
        title: str,
        content: str,
        status: str = "draft",
        tags: list = None,
    ) -> Dict:
        """Publish to Ghost via Admin API."""
        if not settings.GHOST_URL or not settings.GHOST_ADMIN_KEY:
            raise ValueError("Ghost credentials not configured")
        
        try:
            import jwt
            import time
            
            # Generate JWT token
            key_id, secret = settings.GHOST_ADMIN_KEY.split(':')
            iat = int(time.time())
            
            token = jwt.encode(
                {
                    'iat': iat,
                    'exp': iat + 300,
                    'aud': '/admin/',
                },
                bytes.fromhex(secret),
                algorithm='HS256',
                headers={'kid': key_id}
            )
            
            async with httpx.AsyncClient() as client:
                headers = {"Authorization": f"Ghost {token}"}
                
                payload = {
                    "posts": [{
                        "title": title,
                        "markdown": content,
                        "status": status,
                        "tags": tags or [],
                    }]
                }
                
                response = await client.post(
                    f"{settings.GHOST_URL}/ghost/api/admin/posts/",
                    json=payload,
                    headers=headers,
                )
                
                if response.status_code in [200, 201]:
                    data = response.json()["posts"][0]
                    return {
                        "success": True,
                        "external_id": data["id"],
                        "url": data["url"],
                    }
                else:
                    return {
                        "success": False,
                        "error": f"Status {response.status_code}: {response.text}",
                    }
        except Exception as e:
            logger.error("ghost_publish_failed", error=str(e))
            return {"success": False, "error": str(e)}
    
    async def publish_to_devto(
        self,
        title: str,
        content: str,
        tags: list = None,
        published: bool = False,
    ) -> Dict:
        """Publish to Dev.to via API."""
        if not settings.DEVTO_API_KEY:
            raise ValueError("Dev.to API key not configured")
        
        try:
            async with httpx.AsyncClient() as client:
                headers = {"api-key": settings.DEVTO_API_KEY}
                
                payload = {
                    "article": {
                        "title": title,
                        "body_markdown": content,
                        "published": published,
                        "tags": tags or [],
                    }
                }
                
                response = await client.post(
                    "https://dev.to/api/articles",
                    json=payload,
                    headers=headers,
                )
                
                if response.status_code in [200, 201]:
                    data = response.json()
                    return {
                        "success": True,
                        "external_id": str(data["id"]),
                        "url": data["url"],
                    }
                else:
                    return {
                        "success": False,
                        "error": f"Status {response.status_code}: {response.text}",
                    }
        except Exception as e:
            logger.error("devto_publish_failed", error=str(e))
            return {"success": False, "error": str(e)}
