"""Alert event models."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class AlertType(str, Enum):
    DAILY_DIGEST = "daily_digest"
    URGENT_MATCH = "urgent_match"
    CRAWL_ERROR = "crawl_error"
    NEW_HIGH_SCORE = "new_high_score"
    DUE_DATE_APPROACHING = "due_date_approaching"
    BUDGET_ALERT = "budget_alert"


class AlertChannel(str, Enum):
    EMAIL = "email"
    CONSOLE = "console"
    PUBSUB = "pubsub"
    WEBHOOK = "webhook"


class AlertEvent(BaseModel):
    """A notification event dispatched to one or more channels."""

    id: str
    alert_type: AlertType
    title: str
    body: str
    channels: list[AlertChannel] = Field(default_factory=lambda: [AlertChannel.EMAIL])

    # Related entities
    opportunity_ids: list[str] = Field(default_factory=list)
    source_id: str | None = None

    # Delivery state
    sent: bool = Field(default=False)
    sent_at: datetime | None = None
    send_error: str | None = None
    recipients: list[str] = Field(default_factory=list)

    # Metadata
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True

    def to_firestore(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    @classmethod
    def from_firestore(cls, doc_id: str, data: dict[str, Any]) -> "AlertEvent":
        data["id"] = doc_id
        return cls(**data)
