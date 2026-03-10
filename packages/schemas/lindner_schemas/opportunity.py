"""Opportunity data models - the core business entity."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class OpportunityStatus(str, Enum):
    NEW = "new"
    UPDATED = "updated"
    ACTIVE = "active"
    CLOSED = "closed"
    EXPIRED = "expired"
    AWARDED = "awarded"
    CANCELLED = "cancelled"
    UNDER_REVIEW = "under_review"


class ContactInfo(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    organization: str | None = None
    address: str | None = None


class AttachmentRef(BaseModel):
    url: str
    filename: str | None = None
    description: str | None = None
    gcs_path: str | None = None
    size_bytes: int | None = None
    content_type: str | None = None
    downloaded: bool = False


class Opportunity(BaseModel):
    """
    A normalized bid opportunity extracted from a source.

    This is the canonical business entity that drives all downstream
    matching, review, and alerting workflows.
    """

    id: str = Field(description="Unique opportunity ID")
    source_id: str = Field(description="Source this opportunity came from")
    raw_document_id: str = Field(description="Raw document ID this was parsed from")
    crawl_run_id: str = Field(description="Crawl run that discovered this")

    # Core extracted fields
    title: str = Field(description="Bid title / opportunity name", min_length=1, max_length=500)
    issuer: str = Field(default="", description="Issuing organization / agency")
    issuer_type: str = Field(default="", description="public | private | government | unknown")
    bid_number: str = Field(default="", description="Official bid or solicitation number")

    # Geography
    location_raw: str = Field(default="", description="Raw location string from source")
    city: str = Field(default="")
    state: str = Field(default="")
    country: str = Field(default="US")
    region: str = Field(default="")

    # Dates
    due_date: date | None = Field(default=None, description="Submission deadline")
    due_date_raw: str = Field(default="", description="Original date string before parsing")
    publish_date: date | None = None
    pre_bid_date: date | None = None

    # Financial
    estimated_value: float | None = Field(default=None, description="Estimated project value USD")
    estimated_value_raw: str = Field(default="", description="Raw value string before parsing")
    value_currency: str = Field(default="USD")

    # Classification
    project_type: str = Field(default="", description="e.g. commercial, institutional, government")
    project_categories: list[str] = Field(default_factory=list)
    naics_codes: list[str] = Field(default_factory=list)
    csi_codes: list[str] = Field(default_factory=list)

    # Content
    description: str = Field(default="", description="Full description text")
    scope_text: str = Field(default="", description="Scope of work excerpt")
    qualification_requirements: str = Field(default="")
    special_requirements: str = Field(default="")

    # Contact
    contact: ContactInfo = Field(default_factory=ContactInfo)

    # Attachments
    attachment_urls: list[str] = Field(default_factory=list)
    attachments: list[AttachmentRef] = Field(default_factory=list)

    # Source reference
    source_url: str = Field(description="URL of the source page")
    source_name: str = Field(default="")

    # Processing
    status: OpportunityStatus = Field(default=OpportunityStatus.NEW)
    match_score: float | None = Field(default=None, ge=0.0, le=100.0)
    match_priority: str | None = None

    # Versioning / deduplication
    content_fingerprint: str = Field(default="", description="Hash of key fields for dedup")
    version: int = Field(default=1)
    previous_version_id: str | None = None

    # Timestamps
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    last_seen_at: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        use_enum_values = True

    def to_firestore(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    @classmethod
    def from_firestore(cls, doc_id: str, data: dict[str, Any]) -> "Opportunity":
        data["id"] = doc_id
        return cls(**data)


class OpportunityVersion(BaseModel):
    """Immutable snapshot of an opportunity at a point in time."""

    id: str
    opportunity_id: str
    version: int
    snapshot: dict[str, Any] = Field(description="Full opportunity state at this version")
    change_summary: str = Field(default="", description="What changed in this version")
    changed_fields: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def to_firestore(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
