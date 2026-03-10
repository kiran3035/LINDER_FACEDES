"""Integration tests for the self-hosted demo pages."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps" / "api" / "app"))

from demo_content import render_home_page, render_opportunity_page  # noqa: E402


def test_demo_home_lists_seeded_pages() -> None:
    html = render_home_page()

    assert "/demo/listings/public-sector.html" in html
    assert "/demo/listings/private-development.html" in html


def test_demo_opportunity_contains_facade_keywords() -> None:
    html = render_opportunity_page("riverside-justice-center-curtain-wall")

    assert html is not None
    assert "RFP-2026-0042" in html
    assert "curtain wall" in html.lower()
    assert "Riverside County, California" in html
