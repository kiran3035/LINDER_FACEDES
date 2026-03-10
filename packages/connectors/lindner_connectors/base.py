"""Base connector interface - all source connectors implement this."""

from __future__ import annotations

import abc
import asyncio
import hashlib
from dataclasses import dataclass, field
from typing import AsyncIterator

import httpx
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from lindner_logging import get_logger
from lindner_schemas import Source

logger = get_logger(__name__)


@dataclass
class FetchedPage:
    """A single fetched web page or feed entry."""

    url: str
    content: bytes
    content_type: str
    http_status: int
    content_hash: str = field(init=False)
    is_attachment: bool = False
    parent_url: str | None = None
    metadata: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.content_hash = hashlib.sha256(self.content).hexdigest()

    @property
    def text(self) -> str:
        encoding = self.metadata.get("encoding", "utf-8")
        try:
            return self.content.decode(encoding, errors="replace")
        except (LookupError, UnicodeDecodeError):
            return self.content.decode("utf-8", errors="replace")


class RobotsChecker:
    """Cache-backed robots.txt parser."""

    def __init__(self) -> None:
        self._cache: dict[str, object] = {}

    async def is_allowed(
        self,
        url: str,
        user_agent: str,
        client: httpx.AsyncClient | None = None,
    ) -> bool:
        """Return True if the URL is allowed per robots.txt."""
        from urllib.parse import urlparse
        from protego import Protego

        parsed = urlparse(url)
        base = f"{parsed.scheme}://{parsed.netloc}"

        if base not in self._cache:
            owns_client = client is None
            if client is None:
                client = httpx.AsyncClient(follow_redirects=True)
            try:
                resp = await client.get(
                    f"{base}/robots.txt", timeout=10.0, follow_redirects=True
                )
                robots_text = resp.text if resp.status_code == 200 else ""
            except Exception:
                robots_text = ""
            finally:
                if owns_client:
                    await client.aclose()
            self._cache[base] = Protego.parse(robots_text)

        parser = self._cache[base]
        return parser.can_fetch(url, user_agent)


class BaseConnector(abc.ABC):
    """
    Abstract base for all source connectors.

    Subclasses implement discover_urls() and optionally fetch_detail().
    The crawl orchestrator calls these methods and handles retries,
    rate limiting, and storage.

    Enterprise migration: swap HTTP client for proxy-aware client,
    add JavaScript rendering via Playwright for any connector.
    """

    def __init__(self, source: Source) -> None:
        self.source = source
        self.policy = source.crawl_policy
        self.rate_limit = source.rate_limit_policy
        self._robots = RobotsChecker()
        self._request_semaphore = asyncio.Semaphore(
            self.rate_limit.max_concurrent_requests
        )
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "BaseConnector":
        self._client = httpx.AsyncClient(
            headers={
                "User-Agent": self.policy.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
            },
            follow_redirects=True,
            timeout=httpx.Timeout(30.0),
        )
        return self

    async def __aexit__(self, *args: object) -> None:
        if self._client:
            await self._client.aclose()

    @abc.abstractmethod
    async def discover_urls(self) -> AsyncIterator[str]:
        """
        Yield URLs to fetch for this source.

        For RSS: yield entry links.
        For sitemap: yield URLs from sitemap XML.
        For HTML listing: yield detail page links found on listing page.
        """
        ...  # pragma: no cover

    async def fetch(self, url: str) -> FetchedPage | None:
        """
        Fetch a single URL with rate limiting and retries.

        Returns None if URL is disallowed by robots.txt or fetch fails.
        """
        if self.policy.check_robots_txt:
            allowed = await self._robots.is_allowed(
                url, self.policy.user_agent, self._client
            )
            if not allowed:
                logger.info("Robots.txt blocked", extra={"url": url})
                return None

        async with self._request_semaphore:
            return await self._fetch_with_retry(url)

    async def _fetch_with_retry(self, url: str) -> FetchedPage | None:
        """HTTP fetch with exponential backoff retry."""
        async for attempt in AsyncRetrying(
            retry=retry_if_exception_type((httpx.TransportError, httpx.TimeoutException)),
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=2, min=2, max=30),
        ):
            with attempt:
                resp = await self._client.get(url)

                if resp.status_code == 429:
                    # Rate limited - back off
                    retry_after = int(resp.headers.get("Retry-After", "60"))
                    logger.warning(
                        "Rate limited", extra={"url": url, "retry_after": retry_after}
                    )
                    await asyncio.sleep(min(retry_after, 120))
                    raise httpx.TransportError("Rate limited")

                resp.raise_for_status()

                # Respect crawl delay between requests
                await asyncio.sleep(self.rate_limit.delay_between_requests_seconds)

                return FetchedPage(
                    url=str(resp.url),
                    content=resp.content,
                    content_type=resp.headers.get("content-type", ""),
                    http_status=resp.status_code,
                    metadata={
                        "etag": resp.headers.get("etag"),
                        "last_modified": resp.headers.get("last-modified"),
                        "encoding": resp.encoding or "utf-8",
                    },
                )
        return None
