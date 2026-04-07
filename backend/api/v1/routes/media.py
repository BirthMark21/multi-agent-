from uuid import UUID
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from config.dependencies import get_current_user, get_llm_provider
from infrastructure.db.database import get_db_session
from infrastructure.db.models import ContentPieceModel, MediaAssetModel
from infrastructure.cache.redis_client import get_redis
from services.image_generator_service import ImageGeneratorService

router = APIRouter(prefix="/media", tags=["media"])


class GenerateImageRequest(BaseModel):
    content_id: UUID
    prompt: str
    type: str = "featured_image"  # featured_image, thumbnail, social_image
    platform: str = "twitter"  # for social_image


@router.post("/generate-image", status_code=201)
async def generate_image(
    body: GenerateImageRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Generate image for content."""
    # Verify content ownership
    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == body.content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    # Generate image
    image_service = ImageGeneratorService()
    
    if body.type == "featured_image":
        image_path = await image_service.generate_featured_image(body.prompt)
    elif body.type == "thumbnail":
        image_path = await image_service.generate_thumbnail(body.prompt)
    elif body.type == "social_image":
        image_path = await image_service.generate_social_image(body.prompt, body.platform)
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported image type: {body.type}")
    
    if not image_path:
        raise HTTPException(status_code=500, detail="Image generation failed")
    
    # Save media asset
    media_asset = MediaAssetModel(
        content_id=body.content_id,
        type=body.type,
        url=image_path,
        prompt=body.prompt,
        model_used="stable-diffusion-xl",
    )
    
    db.add(media_asset)
    await db.commit()
    await db.refresh(media_asset)
    
    return {
        "id": str(media_asset.id),
        "url": media_asset.url,
        "type": media_asset.type,
    }


@router.get("/{content_id}")
async def list_media_assets(
    content_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """List media assets for content."""
    # Verify content ownership
    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    # Get media assets
    result = await db.execute(
        select(MediaAssetModel).where(MediaAssetModel.content_id == content_id)
    )
    assets = result.scalars().all()
    
    return {
        "assets": [
            {
                "id": str(a.id),
                "type": a.type,
                "url": a.url,
                "alt_text": a.alt_text,
                "created_at": a.created_at,
            }
            for a in assets
        ]
    }


class GenerateChartRequest(BaseModel):
    content_id: UUID
    chart_type: str = "bar"  # bar, line, pie


@router.post("/generate-chart", status_code=201)
async def generate_chart(
    body: GenerateChartRequest,
    db: AsyncSession = Depends(get_db_session),
    redis=Depends(get_redis),
    llm=Depends(get_llm_provider),
    current_user=Depends(get_current_user),
):
    """Generate a chart from content data."""
    from config.dependencies import get_llm_provider as _get_llm
    from agents.chart_generator import ChartGeneratorAgent

    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == body.content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")

    agent = ChartGeneratorAgent(llm, redis)
    state = {
        "report_data": {"title": content.title, "summary": content.content[:1000], "sections": []},
        "chart_type": body.chart_type,
    }
    result_state = await agent.execute(state)

    chart_path = result_state.get("chart_path")
    if not chart_path:
        raise HTTPException(status_code=500, detail="Chart generation failed")

    # Save as media asset
    asset = MediaAssetModel(
        content_id=body.content_id,
        type="chart",
        url=chart_path,
        prompt=f"{body.chart_type} chart",
        model_used="matplotlib",
    )
    db.add(asset)
    await db.commit()
    await db.refresh(asset)

    return {"id": str(asset.id), "url": asset.url, "type": "chart", "chart_data": result_state.get("chart_data")}



class GenerateInfographicRequest(BaseModel):
    content_id: UUID
    infographic_type: str = "stats"  # timeline | comparison | process | stats | hierarchy
    orientation: str = "portrait"    # portrait | landscape | square
    theme_id: Optional[UUID] = None


@router.post("/generate-infographic", status_code=201)
async def generate_infographic(
    body: GenerateInfographicRequest,
    db: AsyncSession = Depends(get_db_session),
    llm=Depends(get_llm_provider),
    redis=Depends(get_redis),
    current_user=Depends(get_current_user),
):
    """Generate an infographic layout from content."""
    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == body.content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")

    # Load theme if provided
    theme_spec = {}
    if body.theme_id:
        from infrastructure.db.models import BrandThemeModel
        theme_result = await db.execute(
            select(BrandThemeModel).where(
                BrandThemeModel.id == body.theme_id,
                BrandThemeModel.user_id == current_user.id,
            )
        )
        theme = theme_result.scalar_one_or_none()
        if theme:
            theme_spec = {
                "colors": {
                    "primary": theme.primary_color,
                    "secondary": theme.secondary_color,
                    "accent": theme.accent_color,
                    "background": theme.background_color,
                    "text": theme.text_color,
                },
            }

    from agents.infographic import InfographicAgent
    agent = InfographicAgent(llm, redis)
    state = {
        "report_data": {"title": content.title, "summary": content.content[:500], "sections": []},
        "theme_spec": theme_spec,
        "infographic_type": body.infographic_type,
        "orientation": body.orientation,
    }
    result_state = await agent.execute(state)
    layout = result_state.get("infographic_layout", {})

    # Save as media asset
    import json
    asset = MediaAssetModel(
        content_id=body.content_id,
        type="infographic",
        url=f"/media/infographic_{body.content_id}.json",
        prompt=json.dumps(layout),
        model_used="infographic_agent",
    )
    db.add(asset)
    await db.commit()
    await db.refresh(asset)

    return {"id": str(asset.id), "layout": layout, "type": "infographic"}
