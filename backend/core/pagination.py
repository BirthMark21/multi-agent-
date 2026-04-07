"""Cursor-based pagination utilities."""
from typing import TypeVar, Generic, List, Optional, Any
from pydantic import BaseModel
import base64
import json
import structlog

logger = structlog.get_logger()

T = TypeVar('T')


class PaginationCursor(BaseModel):
    """Pagination cursor for efficient offset-less pagination."""
    
    @staticmethod
    def encode(data: dict) -> str:
        """Encode cursor data to base64 string."""
        json_str = json.dumps(data)
        return base64.b64encode(json_str.encode()).decode()
    
    @staticmethod
    def decode(cursor: str) -> dict:
        """Decode cursor from base64 string."""
        try:
            json_str = base64.b64decode(cursor.encode()).decode()
            return json.loads(json_str)
        except Exception as e:
            logger.error("cursor_decode_error", cursor=cursor, error=str(e))
            raise ValueError("Invalid cursor")


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response."""
    items: List[T]
    next_cursor: Optional[str] = None
    has_more: bool = False
    total_count: Optional[int] = None
    page_size: int


class PaginationParams(BaseModel):
    """Pagination parameters."""
    cursor: Optional[str] = None
    limit: int = 20
    
    class Config:
        json_schema_extra = {
            "example": {
                "cursor": None,
                "limit": 20
            }
        }


class CursorPaginator:
    """Cursor-based paginator for efficient pagination."""
    
    def __init__(self, page_size: int = 20):
        self.page_size = page_size
    
    async def paginate(
        self,
        query,
        cursor: Optional[str] = None,
        limit: int = 20,
        order_by_field: str = "id"
    ) -> tuple[List[Any], Optional[str], bool]:
        """
        Paginate query results using cursor.
        
        Args:
            query: SQLAlchemy query object
            cursor: Pagination cursor from previous request
            limit: Number of items to return
            order_by_field: Field to order by
        
        Returns:
            Tuple of (items, next_cursor, has_more)
        """
        limit = min(limit, 100)  # Max 100 items per page
        
        # Decode cursor if provided
        cursor_data = {}
        if cursor:
            try:
                cursor_data = PaginationCursor.decode(cursor)
            except ValueError as e:
                logger.warning("invalid_cursor", error=str(e))
                cursor_data = {}
        
        last_id = cursor_data.get("last_id")
        
        # Add cursor filter if provided
        if last_id:
            # Get the field from query
            from sqlalchemy import and_
            query = query.where(getattr(query.froms[0], order_by_field) > last_id)
        
        # Fetch limit + 1 to check if there are more items
        results = await query.limit(limit + 1).all()
        
        has_more = len(results) > limit
        items = results[:limit]
        
        # Generate next cursor
        next_cursor = None
        if has_more and items:
            last_item = items[-1]
            last_id = getattr(last_item, order_by_field)
            next_cursor = PaginationCursor.encode({"last_id": str(last_id)})
        
        logger.info(
            "pagination_executed",
            items_returned=len(items),
            has_more=has_more,
            limit=limit
        )
        
        return items, next_cursor, has_more


# Global paginator instance
paginator = CursorPaginator()
