"""Unit tests for HTML parser."""

from __future__ import annotations

import pytest

from lindner_parser import HTMLParser


@pytest.fixture
def parser():
    return HTMLParser()


class TestHTMLParser:
    def test_extracts_title(self, parser, sample_html):
        result = parser.parse(sample_html, "https://example.com/bid/001")
        assert "Curtain Wall" in result.title

    def test_extracts_bid_number(self, parser, sample_html):
        result = parser.parse(sample_html, "https://example.com/bid/001")
        assert result.bid_number == "RFP-2024-001-CW"

    def test_extracts_due_date(self, parser, sample_html):
        result = parser.parse(sample_html, "https://example.com/bid/001")
        assert result.due_date is not None
        assert result.due_date.year == 2025
        assert result.due_date.month == 6

    def test_extracts_estimated_value(self, parser, sample_html):
        result = parser.parse(sample_html, "https://example.com/bid/001")
        assert result.estimated_value is not None
        assert result.estimated_value == 8_500_000.0

    def test_extracts_email(self, parser, sample_html):
        result = parser.parse(sample_html, "https://example.com/bid/001")
        assert result.contact_email == "jane.smith@austin.gov"

    def test_extracts_phone(self, parser, sample_html):
        result = parser.parse(sample_html, "https://example.com/bid/001")
        assert "(512)" in result.contact_phone or "512" in result.contact_phone

    def test_extracts_scope_text(self, parser, sample_html):
        result = parser.parse(sample_html, "https://example.com/bid/001")
        assert "curtain wall" in result.scope_text.lower() or len(result.description) > 50

    def test_handles_empty_html(self, parser):
        result = parser.parse("<html><body></body></html>", "https://example.com")
        assert result.title == "" or result.title is not None
        assert result.estimated_value is None
        assert result.due_date is None

    def test_raw_text_populated(self, parser, sample_html):
        result = parser.parse(sample_html, "https://example.com/bid/001")
        assert len(result.raw_text) > 50
        assert "curtain wall" in result.raw_text.lower()
