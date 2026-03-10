"""RSS/Atom feed connector."""

from __future__ import annotations

from typing import AsyncIterator

import feedparser

from lindner_logging import get_logger
from .base import BaseConnector, FetchedPage

logger = get_logger(__name__)


class RSSConnector(BaseConnector):
    """
    Fetches and parses RSS/Atom feeds.

    Yields each entry's link as a URL to fetch.
    Also yields the entry content itself as a FetchedPage.
    """

    async def discover_urls(self) -> AsyncIterator[str]:
        """Yield all entry links found in the RSS feed."""
        page = await self.fetch(self.source.base_url)
        if not page:
            logger.warning("Failed to fetch RSS feed", extra={"url": self.source.base_url})
            return

        feed = feedparser.parse(page.text)

        if feed.bozo and not feed.entries:
            logger.error(
                "RSS parse error",
                extra={"url": self.source.base_url, "error": str(feed.bozo_exception)}
            )
            return

        logger.info(
            "RSS feed fetched",
            extra={"url": self.source.base_url, "entries": len(feed.entries)}
        )

        seen = set()
        count = 0
        max_pages = self.policy.max_pages_per_run

        for entry in feed.entries:
            if count >= max_pages:
                break

            link = getattr(entry, "link", None)
            if not link or link in seen:
                continue

            seen.add(link)
            count += 1
            yield link

    async def fetch_feed_entries_as_pages(self) -> list[FetchedPage]:
        """
        Fetch the feed and return each entry as a synthetic FetchedPage.

        Uses entry content directly from the feed (avoids fetching each detail
        page, reducing request count).
        """
        page = await self.fetch(self.source.base_url)
        if not page:
            return []

        feed = feedparser.parse(page.text)
        pages: list[FetchedPage] = []

        for entry in feed.entries[: self.policy.max_pages_per_run]:
            content = (
                getattr(entry, "summary", "")
                or getattr(entry, "description", "")
                or ""
            )
            link = getattr(entry, "link", self.source.base_url)

            pages.append(
                FetchedPage(
                    url=link,
                    content=content.encode("utf-8"),
                    content_type="text/html",
                    http_status=200,
                    metadata={
                        "title": getattr(entry, "title", ""),
                        "published": getattr(entry, "published", ""),
                        "author": getattr(entry, "author", ""),
                        "tags": [t.term for t in getattr(entry, "tags", [])],
                        "feed_source": True,
                    },
                )
            )

        return pages
