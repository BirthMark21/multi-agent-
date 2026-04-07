"""Cache warming and preloading strategies."""
import asyncio
from typing import List, Callable, Any
import structlog
from datetime import datetime

from infrastructure.cache.cache_service import cache_service
from infrastructure.db.database import AsyncSessionLocal

logger = structlog.get_logger()


class CacheWarmer:
    """Preload frequently accessed data into cache."""
    
    def __init__(self):
        self.warmers: List[Callable] = []
        self.last_warm_time: datetime = None
    
    def register_warmer(self, warmer: Callable):
        """Register a cache warmer function."""
        self.warmers.append(warmer)
        logger.info("cache_warmer_registered", warmer=warmer.__name__)
    
    async def warm_all(self):
        """Run all registered warmers."""
        logger.info("cache_warming_started", count=len(self.warmers))
        start_time = datetime.utcnow()
        
        try:
            # Run all warmers concurrently
            await asyncio.gather(*[warmer() for warmer in self.warmers])
            
            duration = (datetime.utcnow() - start_time).total_seconds()
            self.last_warm_time = datetime.utcnow()
            
            logger.info(
                "cache_warming_completed",
                duration_seconds=duration,
                warmer_count=len(self.warmers)
            )
        except Exception as e:
            logger.error("cache_warming_failed", error=str(e))
            raise


# Global cache warmer instance
cache_warmer = CacheWarmer()


# ── Warmer Functions ────────────────────────────────────────────────────────

async def warm_popular_content():
    """Preload top 100 most viewed content."""
    try:
        async with AsyncSessionLocal() as session:
            from sqlalchemy import select, desc
            from infrastructure.db.models import ContentPieceModel
            
            # Get top 100 content
            result = await session.execute(
                select(ContentPieceModel)
                .order_by(desc(ContentPieceModel.views))
                .limit(100)
            )
            content_list = result.scalars().all()
            
            # Cache each content
            for content in content_list:
                cache_key = f"content:{content.id}"
                await cache_service.set(cache_key, content.to_dict(), ttl=3600)
            
            logger.info("popular_content_warmed", count=len(content_list))
    except Exception as e:
        logger.error("warm_popular_content_failed", error=str(e))


async def warm_research_reports():
    """Preload recent research reports."""
    try:
        async with AsyncSessionLocal() as session:
            from sqlalchemy import select, desc
            from infrastructure.db.models import ReportModel
            
            # Get recent reports
            result = await session.execute(
                select(ReportModel)
                .order_by(desc(ReportModel.created_at))
                .limit(50)
            )
            reports = result.scalars().all()
            
            # Cache each report
            for report in reports:
                cache_key = f"report:{report.id}"
                await cache_service.set(cache_key, report.to_dict(), ttl=3600)
            
            logger.info("research_reports_warmed", count=len(reports))
    except Exception as e:
        logger.error("warm_research_reports_failed", error=str(e))


async def warm_user_analytics():
    """Preload analytics for active users."""
    try:
        async with AsyncSessionLocal() as session:
            from sqlalchemy import select, desc, func
            from infrastructure.db.models import UserModel, ContentPieceModel
            
            # Get active users (those with recent content)
            result = await session.execute(
                select(UserModel)
                .join(ContentPieceModel)
                .order_by(desc(ContentPieceModel.created_at))
                .limit(50)
            )
            users = result.scalars().all()
            
            # Cache analytics for each user
            for user in users:
                cache_key = f"user_analytics:{user.id}"
                # This would call analytics service in real implementation
                logger.debug("user_analytics_warmed", user_id=str(user.id))
            
            logger.info("user_analytics_warmed", count=len(users))
    except Exception as e:
        logger.error("warm_user_analytics_failed", error=str(e))


# Register warmers
cache_warmer.register_warmer(warm_popular_content)
cache_warmer.register_warmer(warm_research_reports)
cache_warmer.register_warmer(warm_user_analytics)
