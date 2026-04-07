from uuid import UUID
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.dependencies import get_current_user, get_llm_provider
from infrastructure.db.database import get_db_session
from infrastructure.db.models import ContentPieceModel, SEOAnalysisModel
from services.seo_analyzer_service import SEOAnalyzerService

router = APIRouter(prefix="/seo", tags=["seo"])


class AnalyzeRequest(BaseModel):
    content: str
    title: Optional[str] = ""


class KeywordsRequest(BaseModel):
    content: str
    max_keywords: int = 20


class AltTextRequest(BaseModel):
    image_description: str
    context: Optional[str] = ""


@router.post("/analyze")
async def analyze_seo(
    body: AnalyzeRequest,
    current_user=Depends(get_current_user),
):
    """Full SEO analysis of content."""
    svc = SEOAnalyzerService()
    analysis = svc.analyze(body.content, body.title)
    return analysis


@router.post("/analyze/{content_id}")
async def analyze_content_seo(
    content_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Analyze SEO for a saved content piece and persist results."""
    result = await db.execute(
        select(ContentPieceModel).where(
            ContentPieceModel.id == content_id,
            ContentPieceModel.user_id == current_user.id,
        )
    )
    content = result.scalar_one_or_none()
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")

    svc = SEOAnalyzerService()
    analysis = svc.analyze(content.content, content.title)

    # Upsert SEO analysis record
    existing = await db.execute(
        select(SEOAnalysisModel).where(SEOAnalysisModel.content_id == content_id)
    )
    seo_record = existing.scalar_one_or_none()

    readability = analysis.get("readability_score", {})
    if seo_record:
        seo_record.keywords = analysis.get("keywords", [])
        seo_record.meta_description = analysis.get("meta_description", "")
        seo_record.readability_score = readability.get("flesch_reading_ease")
        seo_record.word_count = analysis.get("word_count", 0)
        seo_record.internal_links = analysis.get("internal_links", [])
        seo_record.external_links = analysis.get("external_links", [])
    else:
        seo_record = SEOAnalysisModel(
            content_id=content_id,
            keywords=analysis.get("keywords", []),
            meta_description=analysis.get("meta_description", ""),
            readability_score=readability.get("flesch_reading_ease"),
            word_count=analysis.get("word_count", 0),
            internal_links=analysis.get("internal_links", []),
            external_links=analysis.get("external_links", []),
        )
        db.add(seo_record)

    # Update content seo_score
    content.seo_score = readability.get("flesch_reading_ease", 0)
    content.readability_score = readability.get("flesch_kincaid_grade", 0)

    await db.commit()
    return analysis


@router.post("/keywords")
async def extract_keywords(
    body: KeywordsRequest,
    current_user=Depends(get_current_user),
):
    """Extract keywords from content."""
    svc = SEOAnalyzerService()
    svc.kw_extractor.top = body.max_keywords
    keywords = svc.extract_keywords(body.content)
    return {"keywords": keywords}


@router.post("/alt-text")
async def generate_alt_text(
    body: AltTextRequest,
    llm=Depends(get_llm_provider),
    current_user=Depends(get_current_user),
):
    """Generate SEO-optimized alt text for an image."""
    from config.settings import settings
    prompt = f"""Write concise, descriptive alt text for an image.

IMAGE DESCRIPTION: {body.image_description}
CONTENT CONTEXT: {body.context}

Rules:
- Max 125 characters
- Describe what's in the image
- Include relevant keywords naturally
- Don't start with "image of" or "picture of"

Return ONLY the alt text:"""

    alt_text = await llm.generate(prompt, model=settings.FAST_LLM_MODEL)
    return {"alt_text": alt_text.strip()[:125]}


@router.get("/{content_id}")
async def get_seo_analysis(
    content_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Get stored SEO analysis for content."""
    result = await db.execute(
        select(SEOAnalysisModel).where(SEOAnalysisModel.content_id == content_id)
    )
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="No SEO analysis found. Run /seo/analyze/{id} first.")

    return {
        "content_id": str(content_id),
        "keywords": record.keywords,
        "meta_description": record.meta_description,
        "readability_score": record.readability_score,
        "word_count": record.word_count,
        "internal_links": record.internal_links,
        "external_links": record.external_links,
        "created_at": record.created_at,
    }
