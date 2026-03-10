"""
Centralized settings using pydantic-settings.

Priority (highest first):
  1. Environment variables
  2. Secret Manager (for secrets)
  3. .env file (local development)
  4. Defaults

All secrets reference Secret Manager via UPPER_CASE env vars whose values
are automatically loaded from Secret Manager when running on GCP.
"""

from __future__ import annotations

import functools
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Platform-wide configuration settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- GCP ---
    gcp_project_id: str = Field(default="", alias="GCP_PROJECT_ID")
    gcp_region: str = Field(default="us-central1", alias="GCP_REGION")
    environment: Literal["dev", "staging", "prod"] = Field(default="dev", alias="ENVIRONMENT")

    # --- Storage ---
    storage_bucket: str = Field(default="", alias="STORAGE_BUCKET")
    use_local_storage: bool = Field(
        default=False,
        alias="USE_LOCAL_STORAGE",
        description="Use local filesystem instead of GCS (for dev)"
    )
    local_storage_path: str = Field(default="/tmp/lindner-storage", alias="LOCAL_STORAGE_PATH")

    # --- Firestore ---
    use_firestore_emulator: bool = Field(default=False, alias="USE_FIRESTORE_EMULATOR")
    firestore_emulator_host: str = Field(
        default="localhost:8080", alias="FIRESTORE_EMULATOR_HOST"
    )

    # --- Auth ---
    jwt_secret_key: str = Field(default="", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(
        default=480, alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES"
    )

    # --- Pub/Sub ---
    crawl_requests_topic: str = Field(default="", alias="CRAWL_REQUESTS_TOPIC")
    enrich_requests_topic: str = Field(default="", alias="ENRICH_REQUESTS_TOPIC")
    score_requests_topic: str = Field(default="", alias="SCORE_REQUESTS_TOPIC")
    alert_events_topic: str = Field(default="", alias="ALERT_EVENTS_TOPIC")

    # --- Crawl limits ---
    max_crawl_pages_per_source: int = Field(default=50, alias="MAX_CRAWL_PAGES_PER_SOURCE")
    max_attachment_downloads_per_run: int = Field(
        default=20, alias="MAX_ATTACHMENT_DOWNLOADS_PER_RUN"
    )
    max_attachment_size_mb: float = Field(default=25.0, alias="MAX_ATTACHMENT_SIZE_MB")
    crawl_request_timeout_seconds: int = Field(default=30, alias="CRAWL_REQUEST_TIMEOUT_SECONDS")
    crawl_max_retries: int = Field(default=3, alias="CRAWL_MAX_RETRIES")

    # --- Feature flags ---
    enable_ai_enrichment: bool = Field(default=False, alias="ENABLE_AI_ENRICHMENT")
    enable_ocr: bool = Field(default=False, alias="ENABLE_OCR")
    enable_playwright: bool = Field(default=False, alias="ENABLE_PLAYWRIGHT")
    enable_demo_brief_agent: bool = Field(default=False, alias="ENABLE_DEMO_BRIEF_AGENT")
    demo_agent_model: str = Field(default="gemini-2.5-flash", alias="DEMO_AGENT_MODEL")

    # --- Email / Alerts ---
    smtp_host: str = Field(default="", alias="SMTP_HOST")
    smtp_port: int = Field(default=587, alias="SMTP_PORT")
    smtp_username: str = Field(default="", alias="SMTP_USERNAME")
    smtp_password: str = Field(default="", alias="SMTP_PASSWORD")
    smtp_from_email: str = Field(default="alerts@lindnerfacades.com", alias="SMTP_FROM_EMAIL")
    smtp_from_name: str = Field(
        default="Lindner Bid Intelligence", alias="SMTP_FROM_NAME"
    )
    alert_recipients: list[str] = Field(default_factory=list, alias="ALERT_RECIPIENTS")

    # --- API ---
    api_cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000"],
        alias="API_CORS_ORIGINS"
    )
    api_rate_limit_per_minute: int = Field(default=60, alias="API_RATE_LIMIT_PER_MINUTE")

    # --- Logging ---
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_format: Literal["json", "text"] = Field(default="json", alias="LOG_FORMAT")

    @field_validator("alert_recipients", mode="before")
    @classmethod
    def parse_recipients(cls, v: str | list) -> list[str]:
        if isinstance(v, str):
            return [r.strip() for r in v.split(",") if r.strip()]
        return v

    @field_validator("api_cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list) -> list[str]:
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    @property
    def is_production(self) -> bool:
        return self.environment == "prod"

    @property
    def is_development(self) -> bool:
        return self.environment == "dev"


@functools.lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance. Call once per process."""
    return Settings()
