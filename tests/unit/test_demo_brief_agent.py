"""Unit tests for deterministic demo briefs."""

from __future__ import annotations

from lindner_ai.demo_brief_agent import build_fallback_brief


def test_build_fallback_brief_uses_grounded_match_data() -> None:
    opportunity = {
        "title": "Unitized Curtain Wall System for Riverside Justice Center",
        "issuer": "Department of General Services, Capital Projects Division",
        "location_raw": "Riverside County, California",
        "due_date": "2026-04-15",
        "estimated_value": 2_400_000.0,
        "contact": {"email": "j.smith@demo.example.gov"},
    }
    match = {
        "overall_score": 82,
        "score_reasons": [
            "Strong facade/envelope keywords: curtain wall, glazing system",
            "Target geography: CA",
        ],
        "flags": ["HIGH_SCORE"],
    }

    brief = build_fallback_brief(opportunity, match)

    assert brief.source == "fallback"
    assert "strong fit" in brief.headline.lower()
    assert brief.why_fit[0].startswith("Strong facade/envelope keywords")
    assert any("Current score: 82/100" == item for item in brief.grounded_facts)
