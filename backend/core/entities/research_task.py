from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ResearchDepth(str, Enum):
    QUICK = "quick"    # 3 sources
    DEEP = "deep"      # 10+ sources


@dataclass
class ResearchTask:
    query: str
    user_id: UUID
    depth: ResearchDepth = ResearchDepth.QUICK
    id: UUID = field(default_factory=uuid4)
    status: TaskStatus = TaskStatus.PENDING
    model_used: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def start(self, model: str) -> None:
        self.status = TaskStatus.RUNNING
        self.model_used = model
        self.started_at = datetime.utcnow()

    def complete(self) -> None:
        self.status = TaskStatus.COMPLETED
        self.completed_at = datetime.utcnow()

    def fail(self, error: str) -> None:
        self.status = TaskStatus.FAILED
        self.error_message = error
        self.completed_at = datetime.utcnow()

    def cancel(self) -> None:
        self.status = TaskStatus.CANCELLED
        self.completed_at = datetime.utcnow()
