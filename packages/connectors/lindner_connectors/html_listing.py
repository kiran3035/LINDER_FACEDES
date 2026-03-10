"""HTML listing page connector - scrapes paginated listing pages for links."""

from __future__ import annotations

import re
from typing import AsyncIterator
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from lindner_logging import get_logger
from .base import BaseConnector

logger = get_logger(__name__)


class HTMLListingConnector(BaseConnector):
    """
    Scrapes an HTML listing page to discover detail page links.

    Handles simple pagination by following "next page" links.
    Filters links by allowed path patterns.
    """

    # Common CSS selectors for bid listing links
    BID_LINK_PATTERNS = [
        "a[href*='bid']",
        "a[href*='rfp']",
        "a[href*='rfq']",
        "a[href*='solicitation']",
        "a[href*='tender']",
        "a[href*='procurement']",
        "a[href*='opportunity']",
        "a[href*='contract']",
        "table.bids a",
        "table.solicitations a",
        ".bid-listing a",
        ".tender-listing a",
        ".opportunity-list a",
    ]

    PAGINATION_PATTERNS = [
        "a[rel='next']",
        "a.next",
        "a.next-page",
        ".pagination a[aria-label='Next']",
        "a:contains('Next')",
        "a[href*='page=']",
    ]

    async def discover_urls(self) -> AsyncIterator[str]:
        """
        Yield detail page URLs found on the listing page and subsequent pages.
        """
        discovered: set[str] = set()
        current_url = self.source.base_url
        page_count = 0
        max_pages = min(self.policy.max_pages_per_run, 20)  # Cap pagination depth

        while current_url and page_count < max_pages:
            page = await self.fetch(current_url)
            if not page:
                break

            soup = BeautifulSoup(page.text, "lxml")
            base_url = self.source.base_url

            # Find all candidate links
            links = self._extract_detail_links(soup, base_url)
            new_links = 0

            for link in links:
                if len(discovered) >= self.policy.max_pages_per_run:
                    return
                if link not in discovered and self._is_allowed_path(link):
                    discovered.add(link)
                    new_links += 1
                    yield link

            logger.debug(
                "Listing page scraped",
                extra={
                    "url": current_url,
                    "links_found": new_links,
                    "total_discovered": len(discovered),
                }
            )

            # Follow pagination
            next_url = self._find_next_page(soup, current_url)
            if next_url == current_url or next_url in discovered:
                break
            current_url = next_url
            page_count += 1

    def _extract_detail_links(self, soup: BeautifulSoup, base_url: str) -> list[str]:
        """Extract all potential detail page links from a listing page."""
        links: set[str] = set()

        for selector in self.BID_LINK_PATTERNS:
            try:
                for a_tag in soup.select(selector):
                    href = a_tag.get("href", "")
                    if href:
                        abs_url = urljoin(base_url, href)
                        if self._is_same_domain(abs_url, base_url):
                            links.add(abs_url)
            except Exception:
                continue

        # If no pattern matched, fall back to all same-domain links
        if not links:
            for a_tag in soup.find_all("a", href=True):
                href = a_tag["href"]
                abs_url = urljoin(base_url, href)
                if self._is_same_domain(abs_url, base_url) and len(abs_url) < 500:
                    links.add(abs_url)

        return list(links)

    def _find_next_page(self, soup: BeautifulSoup, current_url: str) -> str | None:
        """Find the next pagination URL."""
        for selector in self.PAGINATION_PATTERNS:
            try:
                elem = soup.select_one(selector)
                if elem and elem.get("href"):
                    return urljoin(current_url, elem["href"])
            except Exception:
                continue
        return None

    def _is_same_domain(self, url: str, base_url: str) -> bool:
        """Check if a URL is on the same domain as the base URL."""
        try:
            return urlparse(url).netloc == urlparse(base_url).netloc
        except Exception:
            return False

    def _is_allowed_path(self, url: str) -> bool:
        """Apply crawl policy path filters."""
        for pattern in self.policy.excluded_path_patterns:
            if re.search(pattern, url):
                return False

        if self.policy.allowed_path_patterns:
            return any(
                re.search(pattern, url) for pattern in self.policy.allowed_path_patterns
            )
        return True
