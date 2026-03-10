"""
Integration tests for the worker pipeline modules.
Tests the parse -> normalize -> score -> dedupe flow on realistic fixtures.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent.parent / "fixtures"


class TestHTMLParserIntegration:
    """Tests that the parser correctly extracts fields from real HTML fixtures."""

    def test_parses_detail_page(self) -> None:
        from lindner_parser.html_parser import HTMLParser

        html = (FIXTURES / "sample_detail.html").read_text(encoding="utf-8")
        result = HTMLParser().parse(html, url="https://example.gov/rfp-2026-0042")

        assert result is not None
        assert "curtain wall" in result.raw_text.lower() or "curtain wall" in result.title.lower()

    def test_extracts_bid_number(self) -> None:
        from lindner_parser.html_parser import HTMLParser

        html = (FIXTURES / "sample_detail.html").read_text(encoding="utf-8")
        result = HTMLParser().parse(html, url="https://example.gov/rfp-2026-0042")
        assert result.bid_number == "RFP-2026-0042"

    def test_extracts_dollar_value(self) -> None:
        from lindner_parser.html_parser import HTMLParser

        html = (FIXTURES / "sample_detail.html").read_text(encoding="utf-8")
        result = HTMLParser().parse(html, url="https://example.gov/rfp-2026-0042")
        assert result.estimated_value is not None
        assert result.estimated_value == pytest.approx(2_400_000.0, rel=0.01)

    def test_extracts_contact_email(self) -> None:
        from lindner_parser.html_parser import HTMLParser

        html = (FIXTURES / "sample_detail.html").read_text(encoding="utf-8")
        result = HTMLParser().parse(html, url="https://example.gov/rfp-2026-0042")
        assert result.contact_email is not None
        assert "j.smith@dgs.example.gov" in result.contact_email


class TestNormalizerIntegration:
    """Tests the full parse -> normalize pipeline."""

    def test_normalizes_detail_page_to_opportunity(self) -> None:
        from lindner_normalizer.normalizer import Normalizer
        from lindner_parser.html_parser import HTMLParser

        html = (FIXTURES / "sample_detail.html").read_text(encoding="utf-8")
        parsed = HTMLParser().parse(html, url="https://example.gov/rfp-2026-0042")
        normalizer = Normalizer()
        opp = normalizer.normalize(
            parsed=parsed,
            source_id="source-test-001",
            source_name="Test Portal",
            crawl_run_id="run-001",
            raw_document_id="raw-001",
            source_url="https://example.gov/rfp-2026-0042",
        )

        assert opp is not None
        assert opp.source_id == "source-test-001"
        assert opp.bid_number == "RFP-2026-0042"
        assert opp.state == "CA"

    def test_opportunity_has_uuid_id(self) -> None:
        from lindner_normalizer.normalizer import Normalizer
        from lindner_parser.html_parser import HTMLParser

        html = (FIXTURES / "sample_detail.html").read_text(encoding="utf-8")
        parsed = HTMLParser().parse(html, url="https://example.gov/rfp-2026-0042")
        opp = Normalizer().normalize(
            parsed=parsed,
            source_id="source-test-001",
            source_name="Test Portal",
            crawl_run_id="run-001",
            raw_document_id="raw-001",
            source_url="https://example.gov/rfp-2026-0042",
        )
        assert uuid.UUID(opp.id)


class TestScoringIntegration:
    """Tests the scoring pipeline on representative opportunities."""

    @pytest.fixture
    def curtain_wall_opportunity(self):
        from lindner_schemas.opportunity import Opportunity, OpportunityStatus

        return Opportunity(
            id=str(uuid.uuid4()),
            source_id="source-test-001",
            raw_document_id="raw-001",
            crawl_run_id="run-001",
            source_url="https://example.gov/rfp-2026-0042",
            source_name="Test Portal",
            title="High-Performance Unitized Curtain Wall and Structural Glass System",
            bid_number="RFP-2026-0042",
            description=(
                "Facade package with unitized curtain wall, structural glass, glazing system, "
                "spandrel panels, and aluminum composite cladding for a new corporate office tower "
                "in Austin, Texas. Includes AAMA 501 testing, high-performance envelope detailing, "
                "thermal analysis, and exterior wall engineering."
            ),
            issuer="Dept. of General Services",
            location_raw="Austin, Texas",
            state="TX",
            project_type="office",
            estimated_value=8_400_000.0,
            due_date=datetime.now(timezone.utc).date() + timedelta(days=40),
            status=OpportunityStatus.NEW,
        )

    @pytest.fixture
    def interest_profile(self):
        from lindner_schemas.profile import InterestProfile

        return InterestProfile()

    def test_scores_above_zero(self, curtain_wall_opportunity, interest_profile) -> None:
        from lindner_scoring.engine import ScoringEngine

        engine = ScoringEngine()
        result = engine.evaluate(curtain_wall_opportunity, interest_profile)
        assert result.overall_score > 0

    def test_curtain_wall_scores_high(self, curtain_wall_opportunity, interest_profile) -> None:
        from lindner_scoring.engine import ScoringEngine

        engine = ScoringEngine()
        result = engine.evaluate(curtain_wall_opportunity, interest_profile)
        assert result.overall_score >= 60, (
            f"Expected high score for curtain wall opportunity, got {result.overall_score}"
        )

    def test_passes_hard_filters(self, curtain_wall_opportunity, interest_profile) -> None:
        from lindner_scoring.hard_filters import HardFilterStage

        stage = HardFilterStage()
        result = stage.evaluate(curtain_wall_opportunity, interest_profile)
        assert result.passed is True

    def test_irrelevant_opportunity_scores_low(self, interest_profile) -> None:
        from lindner_schemas.opportunity import Opportunity, OpportunityStatus
        from lindner_scoring.engine import ScoringEngine

        opp = Opportunity(
            id=str(uuid.uuid4()),
            source_id="source-test-001",
            raw_document_id="raw-002",
            crawl_run_id="run-001",
            source_url="https://example.gov/ifb-019",
            source_name="Test Portal",
            title="Office Furniture Supply Contract",
            description="Supply and delivery of office furniture to state agencies.",
            issuer="Dept. of Administration",
            location_raw="Springfield, Illinois",
            state="IL",
            estimated_value=180_000.0,
            due_date=datetime.now(timezone.utc).date() + timedelta(days=25),
            status=OpportunityStatus.NEW,
        )
        engine = ScoringEngine()
        result = engine.evaluate(opp, interest_profile)
        assert result.overall_score < 40, (
            f"Office furniture should score low, got {result.overall_score}"
        )


class TestDeduplicationIntegration:
    """Tests the fingerprinting and change detection pipeline."""

    def test_same_document_is_duplicate(self) -> None:
        from lindner_dedupe.fingerprint import ChangeDetector, ChangeType, Fingerprinter
        from lindner_schemas import Opportunity

        opp = Opportunity(
            id="opp-001",
            source_id="source-001",
            raw_document_id="raw-001",
            crawl_run_id="run-001",
            source_url="https://example.gov/rfp-001",
            title="Curtain Wall Project",
            bid_number="RFP-001",
        )
        fingerprint = Fingerprinter.compute(opp)
        opp.content_fingerprint = fingerprint

        detector = ChangeDetector()
        existing_doc = {
            "content_fingerprint": fingerprint,
            "title": "Curtain Wall Project",
            "estimated_value": 1_000_000.0,
        }
        result = detector.detect(opp, existing_doc)
        assert result == ChangeType.DUPLICATE

    def test_new_document_detected(self) -> None:
        from lindner_dedupe.fingerprint import ChangeDetector, ChangeType
        from lindner_schemas import Opportunity

        opp = Opportunity(
            id="opp-999",
            source_id="source-001",
            raw_document_id="raw-999",
            crawl_run_id="run-001",
            source_url="https://example.gov/rfp-999",
            title="New Bid",
            bid_number="RFP-999",
            content_fingerprint="fp-new",
        )

        detector = ChangeDetector()
        result = detector.detect(opp, None)
        assert result == ChangeType.NEW

    def test_changed_value_detected_as_update(self) -> None:
        from lindner_dedupe.fingerprint import ChangeDetector, ChangeType
        from lindner_schemas import Opportunity

        opp = Opportunity(
            id="opp-001",
            source_id="source-001",
            raw_document_id="raw-001",
            crawl_run_id="run-001",
            source_url="https://example.gov/rfp-001",
            title="Curtain Wall Project",
            bid_number="RFP-001",
            content_fingerprint="fp-updated",
        )

        detector = ChangeDetector()
        existing = {
            "content_fingerprint": "fp-old",
            "title": "Curtain Wall Project",
            "estimated_value": 1_000_000.0,
        }
        result = detector.detect(opp, existing)
        assert result == ChangeType.UPDATED
