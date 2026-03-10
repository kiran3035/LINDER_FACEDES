"""Unit tests for the normalizer."""

from __future__ import annotations

import pytest
from lindner_parser.html_parser import ParsedHTMLResult
from lindner_normalizer import Normalizer


@pytest.fixture
def normalizer():
    return Normalizer()


@pytest.fixture
def parsed_result():
    return ParsedHTMLResult(
        title="Curtain Wall System - City Hall Annex",
        issuer="City of Austin, Texas",
        bid_number="RFP-2024-CW-001",
        location_raw="Austin, TX 78701",
        description=(
            "Installation of unitized curtain wall facade system "
            "for the Austin City Hall Annex building."
        ),
        scope_text="Design and install aluminum curtain wall system",
        contact_email="jane@austin.gov",
        contact_phone="(512) 555-0100",
        estimated_value=8_500_000.0,
        estimated_value_raw="$8,500,000",
        raw_text="Curtain wall system installation bid",
    )


class TestNormalizer:
    def test_creates_opportunity_from_parsed(self, normalizer, parsed_result):
        opp = normalizer.normalize(
            parsed=parsed_result,
            source_id="src-001",
            source_name="Austin Procurement",
            raw_document_id="doc-001",
            crawl_run_id="run-001",
            source_url="https://austintexas.gov/bid/001",
        )
        assert opp.title == "Curtain Wall System - City Hall Annex"
        assert opp.source_id == "src-001"
        assert opp.bid_number == "RFP-2024-CW-001"
        assert opp.estimated_value == 8_500_000.0

    def test_extracts_state_from_location(self, normalizer, parsed_result):
        opp = normalizer.normalize(
            parsed=parsed_result,
            source_id="src-001",
            source_name="Test",
            raw_document_id="doc-001",
            crawl_run_id="run-001",
            source_url="https://example.com",
        )
        assert opp.state == "TX"

    def test_classifies_government_issuer(self, normalizer, parsed_result):
        opp = normalizer.normalize(
            parsed=parsed_result,
            source_id="src-001",
            source_name="Test",
            raw_document_id="doc-001",
            crawl_run_id="run-001",
            source_url="https://example.com",
        )
        assert opp.issuer_type == "public"

    def test_classifies_project_type(self, normalizer, parsed_result):
        opp = normalizer.normalize(
            parsed=parsed_result,
            source_id="src-001",
            source_name="Test",
            raw_document_id="doc-001",
            crawl_run_id="run-001",
            source_url="https://example.com",
        )
        assert opp.project_type in ["government", "commercial", "office"]

    def test_opportunity_has_uuid_id(self, normalizer, parsed_result):
        opp = normalizer.normalize(
            parsed=parsed_result,
            source_id="src-001",
            source_name="Test",
            raw_document_id="doc-001",
            crawl_run_id="run-001",
            source_url="https://example.com",
        )
        assert len(opp.id) == 36  # UUID format

    def test_contact_info_populated(self, normalizer, parsed_result):
        opp = normalizer.normalize(
            parsed=parsed_result,
            source_id="src-001",
            source_name="Test",
            raw_document_id="doc-001",
            crawl_run_id="run-001",
            source_url="https://example.com",
        )
        assert opp.contact.email == "jane@austin.gov"
