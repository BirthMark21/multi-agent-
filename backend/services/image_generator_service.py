import httpx
import structlog
from pathlib import Path
from typing import Optional
from config.settings import settings

logger = structlog.get_logger()


class ImageGeneratorService:
    """Generate images using Stable Diffusion API."""
    
    def __init__(self):
        self.base_url = settings.STABLE_DIFFUSION_URL
        self.model = settings.IMAGE_GENERATION_MODEL
        self.storage_path = Path(settings.MEDIA_STORAGE_PATH)
        self.storage_path.mkdir(parents=True, exist_ok=True)
    
    async def generate_featured_image(
        self,
        prompt: str,
        negative_prompt: str = "low quality, blurry, distorted",
        width: int = 1024,
        height: int = 576,
    ) -> Optional[str]:
        """Generate featured image for blog post."""
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.base_url}/sdapi/v1/txt2img",
                    json={
                        "prompt": prompt,
                        "negative_prompt": negative_prompt,
                        "width": width,
                        "height": height,
                        "steps": 30,
                        "cfg_scale": 7.0,
                        "sampler_name": "DPM++ 2M Karras",
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    # Save image
                    import base64
                    import uuid
                    
                    image_data = base64.b64decode(data["images"][0])
                    filename = f"{uuid.uuid4()}.png"
                    filepath = self.storage_path / filename
                    filepath.write_bytes(image_data)
                    
                    logger.info("image_generated", filename=filename)
                    return str(filepath)
                else:
                    logger.error("image_generation_failed", status=response.status_code)
                    return None
        except Exception as e:
            logger.error("image_generation_error", error=str(e))
            return None
    
    async def generate_thumbnail(
        self,
        prompt: str,
        width: int = 1280,
        height: int = 720,
    ) -> Optional[str]:
        """Generate YouTube thumbnail."""
        enhanced_prompt = f"YouTube thumbnail, eye-catching, bold text overlay, {prompt}"
        return await self.generate_featured_image(
            enhanced_prompt,
            width=width,
            height=height
        )
    
    async def generate_social_image(
        self,
        prompt: str,
        platform: str = "twitter",
    ) -> Optional[str]:
        """Generate social media optimized image."""
        dimensions = {
            "twitter": (1200, 675),
            "linkedin": (1200, 627),
            "instagram": (1080, 1080),
            "facebook": (1200, 630),
        }
        
        width, height = dimensions.get(platform, (1200, 630))
        return await self.generate_featured_image(prompt, width=width, height=height)
    
    def generate_prompt_from_content(self, title: str, summary: str) -> str:
        """Generate image prompt from content."""
        # Simple prompt generation - could be enhanced with LLM
        keywords = title.split()[:5]
        return f"Professional, modern illustration of {' '.join(keywords)}, clean design, vibrant colors"
