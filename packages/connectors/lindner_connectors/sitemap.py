"""Sitemap-driven connector - parses sitemap.xml to discover URLs."""

from __future__ import annotations

import re
from typing import AsyncIterator
from xml.etree import ElementTree as ET

from lindner_logging import get_logger
from .base import BaseConnector

logger = get_logger(__name__)

SITEMAP_NS = {
    "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
    "news": "http://www.google.com/schemas/sitemap-news/0.9",
}


class SitemapConnector(BaseConnector):
    """
    Discovers pages via sitemap.xml (and nested sitemap indexes).

    Respects allowed_path_patterns and excluded_path_patterns from CrawlPolicy.
    """

    async def discover_urls(self) -> AsyncIterator[str]:
        """Yield URLs from sitemap, filtering by crawl policy patterns."""
        sitemap_url = self.source.base_url
        if not sitemap_url.endswith(".xml"):
            sitemap_url = sitemap_url.rstrip("/") + "/sitemap.xml"

        async for url in self._parse_sitemap(sitemap_url, depth=0):
            yield url

    async def _parse_sitemap(self, url: str, depth: int) -> AsyncIterator[str]:
        """Recursively parse a sitemap or sitemap index."""
        if depth > 3:
            return

        page = await self.fetch(url)
        if not page:
            return

        try:
            root = ET.fromstring(page.content)
        except ET.ParseError as exc:
            logger.error("Sitemap XML parse error", extra={"url": url, "error": str(exc)})
            return

        # Strip namespace prefix for tag matching
        tag = root.tag.split("}")[-1] if "}" in root.tag else root.tag

        count = 0
        max_pages = self.policy.max_pages_per_run

        if tag == "sitemapindex":
            # This is a sitemap index - recurse into each child sitemap
            for sitemap_elem in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}sitemap"):
                loc = sitemap_elem.findtext(
                    "{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
                )
                if loc:
                    async for url_item in self._parse_sitemap(loc.strip(), depth + 1):
                        yield url_item

        elif tag == "urlset":
            for url_elem in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}url"):
                if count >= max_pages:
                    break

                loc = url_elem.findtext(
                    "{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
                )
                if not loc:
                    continue

                loc = loc.strip()

                # Apply path pattern filters
                if not self._is_allowed_path(loc):
                    continue

                count += 1
                yield loc

    def _is_allowed_path(self, url: str) -> bool:
        """Check if a URL matches the crawl policy path patterns."""
        # If no patterns defined, allow all
        if not self.policy.allowed_path_patterns and not self.policy.excluded_path_patterns:
            return True

        # Check exclusions first
        for pattern in self.policy.excluded_path_patterns:
            if re.search(pattern, url):
                return False

        # If inclusion patterns defined, URL must match at least one
        if self.policy.allowed_path_patterns:
            return any(
                re.search(pattern, url) for pattern in self.policy.allowed_path_patterns
            )

        return True
