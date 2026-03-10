"""Connector factory - instantiates the right connector for a source."""

from __future__ import annotations

from lindner_schemas import Source, SourceType
from lindner_logging import get_logger

from .base import BaseConnector
from .rss import RSSConnector
from .sitemap import SitemapConnector
from .html_listing import HTMLListingConnector
from .detail_page import DetailPageConnector
from .playwright_connector import PlaywrightConnector

logger = get_logger(__name__)

CONNECTOR_MAP: dict[str, type[BaseConnector]] = {
    SourceType.RSS: RSSConnector,
    SourceType.SITEMAP: SitemapConnector,
    SourceType.HTML_LISTING: HTMLListingConnector,
    SourceType.DETAIL_PAGE: DetailPageConnector,
    SourceType.PLAYWRIGHT: PlaywrightConnector,
}


def get_connector(source: Source, enable_playwright: bool = False) -> BaseConnector:
    """
    Return the appropriate connector for a source.

    Args:
        source: The source configuration
        enable_playwright: If False, downgrades PLAYWRIGHT sources to HTML_LISTING

    Returns:
        A connector instance (not yet entered as async context manager)
    """
    source_type = source.source_type

    # Downgrade playwright if not enabled (to save memory costs)
    if source_type == SourceType.PLAYWRIGHT and not enable_playwright:
        logger.warning(
            "Playwright disabled; using HTML listing connector",
            extra={"source_id": source.id}
        )
        source_type = SourceType.HTML_LISTING

    connector_class = CONNECTOR_MAP.get(source_type)
    if not connector_class:
        logger.warning(
            "Unknown source type, defaulting to HTML listing",
            extra={"source_type": source_type, "source_id": source.id}
        )
        connector_class = HTMLListingConnector

    logger.debug(
        "Creating connector",
        extra={"connector": connector_class.__name__, "source_id": source.id}
    )
    return connector_class(source)
