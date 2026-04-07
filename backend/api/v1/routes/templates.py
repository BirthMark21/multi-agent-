import uuid
from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.dependencies import get_current_user
from infrastructure.db.database import get_db_session
from infrastructure.db.models import ContentTemplateModel

router = APIRouter(prefix="/templates", tags=["templates"])

# Built-in templates seeded on first request
BUILTIN_TEMPLATES = [
    # Blog templates
    {"name": "How-To Guide", "format": "blog", "structure": {"sections": ["Introduction", "Prerequisites", "Step-by-Step", "Tips", "Conclusion"]}, "example": "How to [achieve X] in [N] steps"},
    {"name": "Listicle", "format": "blog", "structure": {"sections": ["Hook", "List Items (5-10)", "Conclusion"]}, "example": "10 Best [Topic] Tools in 2025"},
    {"name": "Comparison", "format": "blog", "structure": {"sections": ["Overview", "Criteria", "Option A", "Option B", "Verdict"]}, "example": "[Tool A] vs [Tool B]: Which is Better?"},
    {"name": "Case Study", "format": "blog", "structure": {"sections": ["Challenge", "Solution", "Implementation", "Results", "Lessons"]}, "example": "How [Company] Achieved [Result] with [Method]"},
    {"name": "Tutorial", "format": "blog", "structure": {"sections": ["Introduction", "Setup", "Core Concepts", "Walkthrough", "Next Steps"]}, "example": "Complete [Technology] Tutorial for Beginners"},
    {"name": "Industry Analysis", "format": "blog", "structure": {"sections": ["Market Overview", "Key Trends", "Major Players", "Challenges", "Outlook"]}, "example": "State of [Industry] in 2025"},
    {"name": "Opinion/Thought Leadership", "format": "blog", "structure": {"sections": ["Thesis", "Evidence", "Counterarguments", "Rebuttal", "Call to Action"]}, "example": "Why [Controversial Take] Is Actually Right"},
    # Social templates
    {"name": "Twitter Thread - Educational", "format": "social_twitter", "structure": {"tweets": ["Hook", "Context", "3-5 Key Points", "Summary", "CTA"]}, "example": "Everything you need to know about [topic] 🧵"},
    {"name": "LinkedIn Insight Post", "format": "social_linkedin", "structure": {"sections": ["Hook", "Story/Data", "Lesson", "CTA"]}, "example": "I learned [lesson] after [experience]..."},
    {"name": "Instagram Caption - Educational", "format": "social_instagram", "structure": {"sections": ["Hook", "Value", "Hashtags"]}, "example": "Did you know [fact]? Here's why it matters 👇"},
    # Email templates
    {"name": "Weekly Newsletter", "format": "newsletter", "structure": {"sections": ["Subject", "Preview", "Intro", "Top Stories", "Deep Dive", "Quick Links", "CTA"]}, "example": "This week in [topic]: [headline]"},
    {"name": "Welcome Email", "format": "newsletter", "structure": {"sections": ["Welcome", "What to Expect", "Quick Win", "CTA"]}, "example": "Welcome to [community]! Here's how to get started"},
    {"name": "Promotional Email", "format": "newsletter", "structure": {"sections": ["Subject", "Urgency Hook", "Offer Details", "Social Proof", "CTA", "Deadline"]}, "example": "Last chance: [offer] ends [date]"},
    # Landing page templates
    {"name": "SaaS Landing Page", "format": "landing_page", "structure": {"sections": ["Hero", "Problem", "Solution", "Features", "Pricing", "Testimonials", "FAQ", "CTA"]}, "example": "[Product]: The [category] for [audience]"},
    {"name": "Lead Gen Page", "format": "landing_page", "structure": {"sections": ["Headline", "Value Prop", "Form", "Social Proof", "Trust Signals"]}, "example": "Get your free [resource] today"},
    {"name": "eCommerce Product Page", "format": "landing_page", "structure": {"sections": ["Product Title", "Benefits", "Features", "Reviews", "FAQ", "Buy CTA"]}, "example": "[Product Name] - [Key Benefit]"},
]


class CreateTemplateRequest(BaseModel):
    name: str
    format: str
    structure: dict
    placeholders: Optional[dict] = None
    example: Optional[str] = None


@router.get("")
async def list_templates(
    format: Optional[str] = None,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """List all templates (built-in + custom)."""
    # Seed built-in templates if none exist
    result = await db.execute(select(ContentTemplateModel).limit(1))
    if not result.scalar_one_or_none():
        for t in BUILTIN_TEMPLATES:
            db.add(ContentTemplateModel(
                id=uuid.uuid4(),
                name=t["name"],
                format=t["format"],
                structure=t["structure"],
                placeholders=t.get("placeholders", {}),
                example=t.get("example"),
                created_at=datetime.utcnow(),
            ))
        await db.commit()

    query = select(ContentTemplateModel)
    if format:
        query = query.where(ContentTemplateModel.format == format)

    result = await db.execute(query.order_by(ContentTemplateModel.format, ContentTemplateModel.name))
    templates = result.scalars().all()

    return {
        "templates": [
            {
                "id": str(t.id),
                "name": t.name,
                "format": t.format,
                "structure": t.structure,
                "placeholders": t.placeholders,
                "example": t.example,
            }
            for t in templates
        ]
    }


@router.post("", status_code=201)
async def create_template(
    body: CreateTemplateRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    """Create a custom template."""
    template = ContentTemplateModel(
        id=uuid.uuid4(),
        name=body.name,
        format=body.format,
        structure=body.structure,
        placeholders=body.placeholders or {},
        example=body.example,
        created_at=datetime.utcnow(),
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)

    return {
        "id": str(template.id),
        "name": template.name,
        "format": template.format,
    }


@router.get("/{template_id}")
async def get_template(
    template_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    result = await db.execute(
        select(ContentTemplateModel).where(ContentTemplateModel.id == template_id)
    )
    template = result.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    return {
        "id": str(template.id),
        "name": template.name,
        "format": template.format,
        "structure": template.structure,
        "placeholders": template.placeholders,
        "example": template.example,
    }
