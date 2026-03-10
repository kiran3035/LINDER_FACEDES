"""Source registry data models."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any
import uuid

from pydantic import BaseModel, Field, model_validator


class SourceType(str, Enum):
    RSS = "rss"
    SITEMAP = "sitemap"
    HTML_LISTING = "html_listing"
    DETAIL_PAGE = "detail_page"
    PLAYWRIGHT = "playwright"


class SourceStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    ERROR = "error"
    DISABLED = "disabled"


class RateLimitPolicy(BaseModel):
    """Controls crawl request rate for a source."""

    requests_per_minute: int = Field(default=10, ge=1, le=60)
    delay_between_requests_seconds: float = Field(default=2.0, ge=0.5, le=30.0)
    max_concurrent_requests: int = Field(default=1, ge=1, le=5)
    respect_crawl_delay: bool = Field(default=True, description="Honour robots.txt Crawl-delay")


class CrawlPolicy(BaseModel):
    """Per-source crawl behavior configuration."""

    max_pages_per_run: int = Field(default=50, ge=1, le=500)
    max_depth: int = Field(default=3, ge=1, le=10)
    follow_links: bool = Field(default=False)
    allowed_path_patterns: list[str] = Field(default_factory=list)
    excluded_path_patterns: list[str] = Field(default_factory=list)
    max_attachment_downloads: int = Field(default=10, ge=0, le=100)
    allowed_attachment_extensions: list[str] = Field(
        default_factory=lambda: [".pdf", ".docx", ".xlsx", ".doc"]
    )
    max_attachment_size_mb: float = Field(default=25.0, ge=1.0, le=100.0)
    check_robots_txt: bool = Field(default=True)
    user_agent: str = Field(
        default="LindnerBidBot/1.0 (+https://lindnerfacades.com/bot)"
    )


class SourceAuthConfig(BaseModel):
    """Authentication configuration for sources requiring login."""

    auth_type: str = Field(description="none | basic | cookie | bearer")
    username_secret: str | None = Field(default=None, description="Secret Manager key name")
    password_secret: str | None = Field(default=None, description="Secret Manager key name")
    token_secret: str | None = Field(default=None, description="Secret Manager key name")
    login_url: str | None = Field(default=None)
    login_form_fields: dict[str, str] = Field(default_factory=dict)


class SourceLastRunMeta(BaseModel):
    """Metadata about the last crawl run for this source."""

    last_run_at: datetime | None = None
    last_success_at: datetime | None = None
    last_error_at: datetime | None = None
    last_error_message: str | None = None
    consecutive_failures: int = 0
    pages_crawled_last_run: int = 0
    new_opportunities_last_run: int = 0
    updated_opportunities_last_run: int = 0


class Source(BaseModel):
    """A monitored bid source (tender portal, RSS feed, etc.)."""

    id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique source identifier (Firestore doc ID)",
    )
    name: str = Field(description="Human-readable source name", min_length=1, max_length=200)
    source_type: SourceType
    base_url: str = Field(description="Base URL for the source")
    description: str = Field(default="", max_length=1000)

    # Crawl configuration
    schedule_cron: str = Field(
        default="0 */6 * * *",
        description="Cron expression for crawl frequency"
    )
    parser_strategy: str = Field(
        default="auto",
        description="Parser strategy: auto | rss | sitemap | listing | detail"
    )
    crawl_policy: CrawlPolicy = Field(default_factory=CrawlPolicy)
    rate_limit_policy: RateLimitPolicy = Field(default_factory=RateLimitPolicy)
    auth_config: SourceAuthConfig | None = None

    # Operational state
    status: SourceStatus = Field(default=SourceStatus.ACTIVE)
    enabled: bool = Field(default=True)
    trust_level: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Source reliability score; higher = more trusted"
    )
    tags: list[str] = Field(default_factory=list)
    notes: str = Field(default="", max_length=2000)

    # Metadata
    last_run: SourceLastRunMeta = Field(default_factory=SourceLastRunMeta)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: str = Field(default="system")

    class Config:
        use_enum_values = True

    @model_validator(mode="before")
    @classmethod
    def _coerce_legacy_fields(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        payload = dict(data)
        if "base_url" not in payload and payload.get("url"):
            payload["base_url"] = payload["url"]
        return payload

    @property
    def url(self) -> str:
        """Backward-compatible alias for older callers and fixtures."""
        return self.base_url

    def to_firestore(self) -> dict[str, Any]:
        """Serialize for Firestore storage."""
        return self.model_dump(mode="json")

    @classmethod
    def from_firestore(cls, doc_id: str, data: dict[str, Any]) -> "Source":
        """Deserialize from Firestore document."""
        data["id"] = doc_id
        return cls(**data)
