from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4


@dataclass
class Citation:
    source_url: str
    title: str
    excerpt: str
    credibility_score: float


@dataclass
class ReportSection:
    heading: str
    content: str
    citations: list[Citation] = field(default_factory=list)


@dataclass
class Report:
    task_id: UUID
    title: str
    summary: str
    sections: list[ReportSection] = field(default_factory=list)
    id: UUID = field(default_factory=uuid4)
    version: int = 1
    export_url: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
