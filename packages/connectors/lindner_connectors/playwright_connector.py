"""
Playwright connector - JavaScript-rendered page fallback.

Only used when ENABLE_PLAYWRIGHT=true and source.parser_strategy="playwright".
Requires playwright to be installed: pip install playwright && playwright install chromium

Cost note: Playwright significantly increases Cloud Run memory requirements
(512MB → 1GB+). Keep disabled unless specifically needed.
"""

from __future__ import annotations

from typing import AsyncIterator

from lindner_logging import get_logger
from .base import BaseConnector, FetchedPage

logger = get_logger(__name__)


class PlaywrightConnector(BaseConnector):
    """
    Fetches JavaScript-heavy pages using headless Chromium.

    Falls back to httpx if playwright is not installed.
    """

    async def discover_urls(self) -> AsyncIterator[str]:
        yield self.source.base_url

    async def fetch_rendered(self, url: str) -> FetchedPage | None:
        """Fetch a page with full JS rendering."""
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            logger.warning(
                "Playwright not installed; falling back to httpx",
                extra={"url": url}
            )
            return await self.fetch(url)

        logger.info("Fetching with Playwright", extra={"url": url})

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=True,
                    args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
                )
                context = await browser.new_context(
                    user_agent=self.policy.user_agent,
                    viewport={"width": 1280, "height": 720},
                )
                page = await context.new_page()

                # Block unnecessary resources to speed up loading
                await page.route(
                    "**/*.{png,jpg,jpeg,gif,svg,ico,woff,woff2,ttf,css}",
                    lambda route: route.abort(),
                )

                response = await page.goto(url, wait_until="networkidle", timeout=30000)
                if not response:
                    return None

                content = await page.content()
                await browser.close()

                return FetchedPage(
                    url=url,
                    content=content.encode("utf-8"),
                    content_type="text/html",
                    http_status=response.status,
                    metadata={"playwright": True},
                )

        except Exception as exc:
            logger.error("Playwright fetch failed", extra={"url": url, "error": str(exc)})
            return None
