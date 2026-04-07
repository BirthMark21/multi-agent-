"""Domain events for event-driven architecture."""
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID
from typing import Any


@dataclass
class DomainEvent:
    """Base class for domain events."""
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


@dataclass
class TaskCreatedEvent(DomainEvent):
    """Event fired when a research task is created."""
    task_id: UUID
    user_id: UUID
    query: str


@dataclass
class TaskStartedEvent(DomainEvent):
    """Event fired when a research task starts execution."""
    task_id: UUID
    user_id: UUID
    model: str


@dataclass
class TaskCompletedEvent(DomainEvent):
    """Event fired when a research task completes successfully."""
    task_id: UUID
    user_id: UUID
    duration_seconds: float


@dataclass
class TaskFailedEvent(DomainEvent):
    """Event fired when a research task fails."""
    task_id: UUID
    user_id: UUID
    error: str


@dataclass
class ReportCreatedEvent(DomainEvent):
    """Event fired when a report is created."""
    report_id: UUID
    task_id: UUID
    user_id: UUID


@dataclass
class ReportUpdatedEvent(DomainEvent):
    """Event fired when a report is updated."""
    report_id: UUID
    task_id: UUID
    user_id: UUID
    version: int


@dataclass
class ContentCreatedEvent(DomainEvent):
    """Event fired when content is generated."""
    content_id: UUID
    user_id: UUID
    format: str


@dataclass
class ContentPublishedEvent(DomainEvent):
    """Event fired when content is published."""
    content_id: UUID
    user_id: UUID
    platform: str
