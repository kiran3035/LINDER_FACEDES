"""Crawl run tracking models."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class CrawlRunStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"  # Completed with some errors


class CrawlStats(BaseModel):
    """Counters accumulated during a crawl run."""

    pages_discovered: int = 0
    pages_fetched: int = 0
    pages_failed: int = 0
    pages_skipped: int = 0
    new_documents: int = 0
    updated_documents: int = 0
    duplicate_documents: int = 0
    attachments_downloaded: int = 0
    attachments_failed: int = 0
    opportunities_created: int = 0
    opportunities_updated: int = 0
    bytes_downloaded: int = 0


class CrawlRun(BaseModel):
    """A single crawl run for one source."""

    id: str = Field(description="Unique crawl run ID")
    source_id: str = Field(description="ID of the source being crawled")
    source_name: str = Field(default="")

    status: CrawlRunStatus = Field(default=CrawlRunStatus.PENDING)
    triggered_by: str = Field(
        default="scheduler",
        description="scheduler | api | manual"
    )

    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    duration_seconds: float | None = None

    stats: CrawlStats = Field(default_factory=CrawlStats)

    error_message: str | None = None
    error_traceback: str | None = None

    # Links to raw documents created in this run
    raw_document_ids: list[str] = Field(default_factory=list)

    # GCS path prefix for this run's snapshots
    snapshot_prefix: str = Field(default="")

    # Processing log for auditability
    log_entries: list[dict[str, Any]] = Field(default_factory=list)

    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True

    def to_firestore(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    @classmethod
    def from_firestore(cls, doc_id: str, data: dict[str, Any]) -> "CrawlRun":
        data["id"] = doc_id
        return cls(**data)

    def add_log(self, level: str, message: str, **kwargs: Any) -> None:
        """Append a structured log entry to the run's audit trail."""
        self.log_entries.append({
            "timestamp": datetime.utcnow().isoformat(),
            "level": level,
            "message": message,
            **kwargs,
        })
