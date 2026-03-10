"""Raw document models - HTML snapshots and downloaded attachments."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    HTML_PAGE = "html_page"
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    RSS_ENTRY = "rss_entry"
    SITEMAP_URL = "sitemap_url"
    OTHER = "other"


class RawDocument(BaseModel):
    """A raw fetched document - either a web page or an attachment."""

    id: str = Field(description="Unique document ID")
    source_id: str = Field(description="Parent source ID")
    crawl_run_id: str = Field(description="Crawl run that fetched this document")

    url: str = Field(description="Original URL of the document")
    canonical_url: str = Field(default="", description="Normalized URL after redirects")
    document_type: DocumentType = Field(default=DocumentType.HTML_PAGE)

    # Content storage
    content_hash: str = Field(description="SHA256 hash of raw content for deduplication")
    gcs_path: str = Field(description="GCS path where raw content is stored")
    content_size_bytes: int = Field(default=0)

    # HTTP metadata
    http_status_code: int | None = None
    content_type: str | None = None
    last_modified: datetime | None = None
    etag: str | None = None

    # Extracted text (populated by parser)
    extracted_text: str = Field(default="", description="Plain text extracted from document")
    extracted_text_truncated: bool = Field(default=False)

    # Processing state
    is_new: bool = Field(default=True, description="True if content hash changed from last run")
    previous_hash: str | None = Field(default=None, description="Hash from last crawl run")

    # Parent-child relationship (attachment → listing page)
    parent_url: str | None = None
    is_attachment: bool = Field(default=False)

    fetched_at: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Link to opportunity if this document was processed
    opportunity_id: str | None = None

    class Config:
        use_enum_values = True

    def to_firestore(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    @classmethod
    def from_firestore(cls, doc_id: str, data: dict[str, Any]) -> "RawDocument":
        data["id"] = doc_id
        return cls(**data)
