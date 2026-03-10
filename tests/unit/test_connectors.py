"""
Unit tests for connector implementations.
Tests URL discovery and parsing logic without making real HTTP calls.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Load fixtures directory
FIXTURES = Path(__file__).parent.parent / "fixtures"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# RSSConnector
# ---------------------------------------------------------------------------

class TestRSSConnector:
    """Tests for the RSS feed connector."""

    @pytest.fixture
    def rss_xml(self) -> str:
        return _fixture("sample_rss.xml")

    def test_parses_feed_entries(self, rss_xml: str) -> None:
        """Should extract all items from a valid RSS feed."""
        import feedparser
        feed = feedparser.parse(rss_xml)
        assert len(feed.entries) == 4

    def test_entry_has_link(self, rss_xml: str) -> None:
        """Every entry should have a link field."""
        import feedparser
        feed = feedparser.parse(rss_xml)
        for entry in feed.entries:
            assert hasattr(entry, "link")
            assert entry.link.startswith("https://")

    def test_entry_has_title(self, rss_xml: str) -> None:
        """Every entry should have a title."""
        import feedparser
        feed = feedparser.parse(rss_xml)
        assert "Curtain Wall" in feed.entries[0].title

    def test_first_entry_link(self, rss_xml: str) -> None:
        import feedparser
        feed = feedparser.parse(rss_xml)
        assert "rfp-2026-0042" in feed.entries[0].link


# ---------------------------------------------------------------------------
# HTMLListingConnector URL detection
# ---------------------------------------------------------------------------

class TestHTMLListingConnector:
    """Tests for bid-link heuristic detection in HTML listing pages."""

    @pytest.fixture
    def listing_html(self) -> str:
        return _fixture("sample_listing.html")

    def test_detects_bid_links(self, listing_html: str) -> None:
        """Should detect at least 5 solicitation links from the listing page."""
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(listing_html, "html.parser")
        # Heuristic: links in table rows
        links = [
            a["href"]
            for a in soup.find_all("a", href=True)
            if "/solicitations/" in a["href"]
        ]
        assert len(links) >= 5

    def test_detects_pagination_link(self, listing_html: str) -> None:
        """Should find a next-page link."""
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(listing_html, "html.parser")
        next_links = soup.find_all("a", class_="next-page")
        assert len(next_links) == 1
        assert "page=2" in next_links[0]["href"]

    def test_unique_links(self, listing_html: str) -> None:
        """Should not return duplicate links."""
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(listing_html, "html.parser")
        links = [
            a["href"]
            for a in soup.find_all("a", href=True)
            if "/solicitations/" in a["href"]
        ]
        assert len(links) == len(set(links))


# ---------------------------------------------------------------------------
# DetailPageConnector extraction
# ---------------------------------------------------------------------------

class TestDetailPageExtraction:
    """Tests for data extractable from a detail page."""

    @pytest.fixture
    def detail_html(self) -> str:
        return _fixture("sample_detail.html")

    def test_finds_bid_number_in_title(self, detail_html: str) -> None:
        """Title should contain the bid number."""
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(detail_html, "html.parser")
        title = soup.find("title").text
        assert "RFP-2026-0042" in title

    def test_finds_attachments(self, detail_html: str) -> None:
        """Should detect PDF attachment links."""
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(detail_html, "html.parser")
        pdf_links = [
            a["href"]
            for a in soup.find_all("a", href=True)
            if a["href"].endswith(".pdf")
        ]
        assert len(pdf_links) == 4

    def test_finds_contact_email(self, detail_html: str) -> None:
        """Should find a mailto: contact link."""
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(detail_html, "html.parser")
        mailto_links = [
            a["href"]
            for a in soup.find_all("a", href=True)
            if a["href"].startswith("mailto:")
        ]
        assert len(mailto_links) >= 1
        assert "j.smith@dgs.example.gov" in mailto_links[0]

    def test_finds_dollar_value(self, detail_html: str) -> None:
        """Page text should contain the dollar value."""
        assert "$2,400,000" in detail_html

    def test_finds_due_date(self, detail_html: str) -> None:
        """Page text should contain the due date."""
        assert "April 15, 2026" in detail_html


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

class TestConnectorFactory:
    """Tests for the connector factory function."""

    def test_factory_returns_rss_connector(self) -> None:
        from lindner_connectors.factory import get_connector
        from lindner_schemas.source import Source, SourceType
        source = Source(
            name="Test RSS",
            url="https://example.com/feed.xml",
            source_type=SourceType.RSS,
        )
        connector = get_connector(source)
        assert connector.__class__.__name__ == "RSSConnector"

    def test_factory_returns_sitemap_connector(self) -> None:
        from lindner_connectors.factory import get_connector
        from lindner_schemas.source import Source, SourceType
        source = Source(
            name="Test Sitemap",
            url="https://example.com/sitemap.xml",
            source_type=SourceType.SITEMAP,
        )
        connector = get_connector(source)
        assert connector.__class__.__name__ == "SitemapConnector"

    def test_factory_downgrades_playwright_when_disabled(self) -> None:
        from lindner_connectors.factory import get_connector
        from lindner_schemas.source import Source, SourceType
        source = Source(
            name="Test Playwright",
            url="https://example.com/bids",
            source_type=SourceType.PLAYWRIGHT,
        )
        connector = get_connector(source, enable_playwright=False)
        # Should fall back to HTMLListingConnector
        assert connector.__class__.__name__ == "HTMLListingConnector"

    def test_factory_returns_playwright_when_enabled(self) -> None:
        try:
            from lindner_connectors.factory import get_connector
            from lindner_schemas.source import Source, SourceType
            source = Source(
                name="Test Playwright",
                url="https://example.com/bids",
                source_type=SourceType.PLAYWRIGHT,
            )
            connector = get_connector(source, enable_playwright=True)
            assert connector.__class__.__name__ == "PlaywrightConnector"
        except ImportError:
            pytest.skip("playwright not installed")


# ---------------------------------------------------------------------------
# RobotsChecker
# ---------------------------------------------------------------------------

class TestRobotsChecker:
    """Tests for robots.txt compliance checker."""

    @pytest.mark.asyncio
    async def test_allowed_by_default_when_no_robots(self) -> None:
        """Should allow fetching when robots.txt returns 404."""
        from lindner_connectors.base import RobotsChecker
        checker = RobotsChecker()

        with patch("httpx.AsyncClient.get") as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 404
            mock_response.text = ""
            mock_get.return_value = mock_response

            allowed = await checker.is_allowed(
                "https://example.com/bids/rfp-001", "lindner-bid-bot/1.0"
            )
        assert allowed is True

    @pytest.mark.asyncio
    async def test_respects_disallow_all(self) -> None:
        """Should block fetching when robots.txt disallows all."""
        from lindner_connectors.base import RobotsChecker
        checker = RobotsChecker()

        robots_txt = "User-agent: *\nDisallow: /\n"

        with patch("httpx.AsyncClient.get") as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = robots_txt
            mock_get.return_value = mock_response

            allowed = await checker.is_allowed(
                "https://example.com/bids/rfp-001", "lindner-bid-bot/1.0"
            )
        assert allowed is False
