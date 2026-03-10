"""pytest configuration and shared fixtures."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import MagicMock
import pytest

ROOT = Path(__file__).resolve().parents[1]
for rel_path in [
    "apps/api",
    "apps/worker",
    "packages/ai",
    "packages/alerts",
    "packages/auth",
    "packages/config",
    "packages/connectors",
    "packages/dedupe",
    "packages/logging",
    "packages/normalizer",
    "packages/parser",
    "packages/scoring",
    "packages/schemas",
    "packages/storage",
]:
    sys.path.insert(0, str(ROOT / rel_path))

# Use local storage and Firestore emulator for tests
os.environ.setdefault("USE_LOCAL_STORAGE", "true")
os.environ.setdefault("LOCAL_STORAGE_PATH", "/tmp/lindner-test-storage")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-testing-only")
os.environ.setdefault("ENVIRONMENT", "dev")
os.environ.setdefault("LOG_FORMAT", "text")
os.environ.setdefault("LOG_LEVEL", "WARNING")


@pytest.fixture
def mock_firestore(monkeypatch):
    from lindner_auth import hash_password
    from app.core import dependencies

    mock = MagicMock()
    admin_user = {
        "id": "user-admin-001",
        "email": "admin@lindner-facades.com",
        "role": "admin",
        "active": True,
        "password_hash": hash_password("test-password"),
    }

    def get_user_by_email(email: str):
        if email.lower().strip() == admin_user["email"]:
            return dict(admin_user)
        return None

    mock.get_user_by_email.side_effect = get_user_by_email
    mock.get_opportunity_with_match.return_value = (None, None)

    monkeypatch.setattr(dependencies, "_firestore", mock)
    yield mock
    monkeypatch.setattr(dependencies, "_firestore", None)


@pytest.fixture
def mock_storage(monkeypatch):
    from app.core import dependencies

    mock = MagicMock()
    mock.generate_signed_url.side_effect = lambda path, expiration_minutes=60: (
        f"https://storage.example.test/{path}?exp={expiration_minutes}"
    )

    monkeypatch.setattr(dependencies, "_storage", mock)
    yield mock
    monkeypatch.setattr(dependencies, "_storage", None)


@pytest.fixture
def sample_html() -> str:
    """Sample bid opportunity HTML page."""
    return """
    <html>
    <head><title>RFP-2024-001: Curtain Wall System Installation</title></head>
    <body>
    <h1>Request for Proposal: Curtain Wall System Installation</h1>
    <p class="agency-name">City of Austin, Texas</p>
    <p>
      The City of Austin is soliciting proposals for the design and installation
      of a high-performance curtain wall facade system for the new City Hall Annex
      building located at 123 Main Street, Austin, TX 78701.
    </p>
    <div class="bid-details">
      <p>Bid Number: RFP-2024-001-CW</p>
      <p>Due Date: June 15, 2025</p>
      <p>Estimated Budget: $8,500,000</p>
      <p>Contact: Jane Smith, jane.smith@austin.gov, (512) 555-0100</p>
    </div>
    <h2>Scope of Work</h2>
    <p>
      Contractor shall provide engineering, procurement, fabrication, and installation
      of a unitized aluminum curtain wall system with high-performance glazing.
      The facade system must achieve a minimum U-value of 0.30 and comply with
      ASTM E283, E330, and E331 test standards.
    </p>
    <h2>Qualifications</h2>
    <p>
      Minimum 10 years experience in curtain wall installation. Must have completed
      at least 5 projects of similar scope and value in the past 7 years.
    </p>
    <a href="/docs/rfp-2024-001.pdf">Download RFP Document (PDF)</a>
    </body>
    </html>
    """


@pytest.fixture
def sample_source_data() -> dict:
    """Sample source configuration."""
    return {
        "id": "test-source-001",
        "name": "Test Tender Portal",
        "source_type": "html_listing",
        "base_url": "https://example.com/bids",
        "description": "Test source",
        "schedule_cron": "0 */6 * * *",
        "parser_strategy": "auto",
        "enabled": True,
        "trust_level": 7,
        "tags": ["test"],
        "notes": "",
        "crawl_policy": {
            "max_pages_per_run": 10,
            "max_depth": 2,
            "follow_links": False,
            "allowed_path_patterns": [],
            "excluded_path_patterns": [],
            "max_attachment_downloads": 5,
            "allowed_attachment_extensions": [".pdf", ".docx"],
            "max_attachment_size_mb": 10.0,
            "check_robots_txt": False,
            "user_agent": "TestBot/1.0",
        },
        "rate_limit_policy": {
            "requests_per_minute": 10,
            "delay_between_requests_seconds": 1.0,
            "max_concurrent_requests": 1,
            "respect_crawl_delay": False,
        },
        "status": "active",
        "last_run": {
            "last_run_at": None,
            "last_success_at": None,
            "last_error_at": None,
            "last_error_message": None,
            "consecutive_failures": 0,
            "pages_crawled_last_run": 0,
            "new_opportunities_last_run": 0,
            "updated_opportunities_last_run": 0,
        },
        "created_at": "2024-01-01T00:00:00",
        "updated_at": "2024-01-01T00:00:00",
        "created_by": "test",
    }
