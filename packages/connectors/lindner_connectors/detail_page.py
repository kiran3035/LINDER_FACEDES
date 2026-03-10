"""Detail page connector - fetches individual opportunity/bid pages."""

from __future__ import annotations

from typing import AsyncIterator
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from lindner_logging import get_logger
from .base import BaseConnector, FetchedPage

logger = get_logger(__name__)

# Common attachment file extensions
ATTACHMENT_EXTENSIONS = {
    ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt",
    ".zip", ".rar", ".7z", ".txt", ".csv", ".rtf",
}


class DetailPageConnector(BaseConnector):
    """
    Fetches a known detail/bid page and discovers attachments.

    Used when the source is a direct URL to a bid page (not a listing).
    Also used by the crawl orchestrator after the listing connector
    discovers URLs.
    """

    async def discover_urls(self) -> AsyncIterator[str]:
        """Yield just the base URL (single known page)."""
        yield self.source.base_url

    async def fetch_with_attachments(
        self, url: str
    ) -> tuple[FetchedPage | None, list[FetchedPage]]:
        """
        Fetch a detail page and all its downloadable attachments.

        Returns:
            Tuple of (main page, list of attachment pages)
        """
        main_page = await self.fetch(url)
        if not main_page:
            return None, []

        attachment_urls = self._extract_attachment_urls(main_page.text, url)
        attachments: list[FetchedPage] = []

        downloaded = 0
        max_downloads = self.policy.max_attachment_downloads
        max_size = self.policy.max_attachment_size_mb * 1024 * 1024

        for att_url in attachment_urls:
            if downloaded >= max_downloads:
                logger.info(
                    "Max attachment downloads reached",
                    extra={"url": url, "limit": max_downloads}
                )
                break

            # Check content-length before downloading
            try:
                head_resp = await self._client.head(att_url, timeout=10.0)
                content_length = int(head_resp.headers.get("content-length", 0))
                if content_length > max_size:
                    logger.info(
                        "Attachment too large, skipping",
                        extra={"url": att_url, "size": content_length, "max": max_size}
                    )
                    continue
            except Exception:
                pass  # Proceed without size check if HEAD fails

            att_page = await self.fetch(att_url)
            if att_page:
                att_page.is_attachment = True
                att_page.parent_url = url
                attachments.append(att_page)
                downloaded += 1

        return main_page, attachments

    def _extract_attachment_urls(self, html: str, base_url: str) -> list[str]:
        """Find all download links in the page HTML."""
        soup = BeautifulSoup(html, "lxml")
        attachment_urls: list[str] = []
        seen: set[str] = set()

        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"].strip()
            if not href:
                continue

            abs_url = urljoin(base_url, href)

            # Check if it looks like an attachment
            parsed = urlparse(abs_url)
            path = parsed.path.lower()
            ext = "." + path.rsplit(".", 1)[-1] if "." in path else ""

            is_attachment = (
                ext in ATTACHMENT_EXTENSIONS
                or any(kw in path for kw in ["/download/", "/file/", "/attachment/", "/document/"])
                or any(kw in href.lower() for kw in ["download", "attachment", "file", "document"])
            )

            # Check allowed extensions from policy
            if self.policy.allowed_attachment_extensions:
                is_attachment = is_attachment and (
                    ext in set(self.policy.allowed_attachment_extensions)
                )

            if is_attachment and abs_url not in seen:
                seen.add(abs_url)
                attachment_urls.append(abs_url)

        return attachment_urls
