"""
Crawl job - discovers and fetches bid opportunities from all active sources.

Flow per source:
  1. Get connector (RSS/Sitemap/HTML/Detail)
  2. Discover URLs
  3. Fetch each page
  4. Store raw snapshot to GCS
  5. Save RawDocument to Firestore
  6. Publish doc ID to enrich topic
  7. Update CrawlRun stats
  8. Update Source last_run metadata
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any

from lindner_config import get_settings
from lindner_connectors import get_connector
from lindner_logging import get_logger
from lindner_schemas import Source, CrawlRun, CrawlRunStatus, RawDocument, DocumentType
from lindner_storage import FirestoreAdapter, GCSAdapter, LocalStorageAdapter

logger = get_logger(__name__)


async def run_crawl(source_id: str | None = None) -> None:
    """
    Main crawl job entrypoint.

    If source_id is provided, crawl only that source.
    Otherwise, crawl all active enabled sources.
    """
    settings = get_settings()

    # Initialize storage
    db = FirestoreAdapter(project_id=settings.gcp_project_id or None)
    if settings.use_local_storage or not settings.storage_bucket:
        storage = LocalStorageAdapter(base_path=settings.local_storage_path)
    else:
        storage = GCSAdapter(
            bucket_name=settings.storage_bucket,
            project_id=settings.gcp_project_id or None,
        )

    # Get sources to crawl
    if source_id:
        source_data = db.get("sources", source_id)
        if not source_data:
            logger.error("Source not found", extra={"source_id": source_id})
            return
        sources_to_crawl = [source_data]
    else:
        sources_to_crawl = db.get_active_sources()

    logger.info("Starting crawl run", extra={"source_count": len(sources_to_crawl)})

    for source_data in sources_to_crawl:
        if not source_data.get("enabled", True):
            continue
        source = Source.from_firestore(source_data["id"], source_data)
        await _crawl_source(source, db, storage, settings)


async def _crawl_source(
    source: Source,
    db: FirestoreAdapter,
    storage: Any,
    settings: Any,
) -> CrawlRun:
    """Crawl a single source and return the completed CrawlRun."""
    run_id = str(uuid.uuid4())
    run = CrawlRun(
        id=run_id,
        source_id=source.id,
        source_name=source.name,
        status=CrawlRunStatus.RUNNING,
        triggered_by="worker",
        started_at=datetime.utcnow(),
        snapshot_prefix=f"snapshots/{source.id}/{run_id}/",
    )

    db.set("crawl_runs", run_id, run.to_firestore())
    run.add_log("INFO", f"Crawl started for {source.name}", url=source.base_url)

    logger.info(
        "Crawling source",
        extra={"source_id": source.id, "source_name": source.name, "run_id": run_id}
    )

    try:
        connector = get_connector(source, enable_playwright=settings.enable_playwright)
        pages_processed = 0
        max_pages = min(
            source.crawl_policy.max_pages_per_run,
            settings.max_crawl_pages_per_source,
        )

        async with connector as conn:
            async for url in conn.discover_urls():
                if pages_processed >= max_pages:
                    logger.info(
                        "Max pages reached",
                        extra={"source_id": source.id, "limit": max_pages}
                    )
                    break

                page = await conn.fetch(url)
                if not page:
                    run.stats.pages_failed += 1
                    continue

                run.stats.pages_fetched += 1
                pages_processed += 1

                # Check if content changed (dedup by hash)
                content_hash = page.content_hash
                is_new_content = True

                # Look for existing doc with this URL
                existing_docs = db.list_all(
                    "raw_documents",
                    filters=[
                        ("source_id", "==", source.id),
                        ("url", "==", url),
                    ],
                    limit=1,
                )

                if existing_docs:
                    existing_doc = existing_docs[0]
                    if existing_doc.get("content_hash") == content_hash:
                        run.stats.duplicate_documents += 1
                        logger.debug("No change detected", extra={"url": url})
                        continue
                    is_new_content = False

                # Store snapshot to GCS/local
                gcs_path = storage.snapshot_path(source.id, run_id, url)
                storage.upload_bytes(
                    page.content,
                    gcs_path,
                    content_type=page.content_type or "text/html",
                    metadata={"source_id": source.id, "url": url, "run_id": run_id},
                )

                # Create RawDocument record
                doc_id = str(uuid.uuid4())
                raw_doc = RawDocument(
                    id=doc_id,
                    source_id=source.id,
                    crawl_run_id=run_id,
                    url=url,
                    canonical_url=url,
                    document_type=_detect_doc_type(page.content_type, url),
                    content_hash=content_hash,
                    gcs_path=gcs_path,
                    content_size_bytes=len(page.content),
                    http_status_code=page.http_status,
                    content_type=page.content_type,
                    is_new=is_new_content,
                    previous_hash=existing_docs[0].get("content_hash") if existing_docs else None,
                )

                db.set("raw_documents", doc_id, raw_doc.to_firestore())
                run.raw_document_ids.append(doc_id)

                if is_new_content:
                    run.stats.new_documents += 1
                else:
                    run.stats.updated_documents += 1

                # Publish to enrich topic
                await _publish_enrich_request(doc_id, source.id, settings)

                run.add_log("DEBUG", f"Page processed: {url}", doc_id=doc_id)

        # Mark run as completed
        run.status = CrawlRunStatus.COMPLETED
        run.add_log("INFO", "Crawl completed", stats=run.stats.model_dump())

    except Exception as exc:
        run.status = CrawlRunStatus.FAILED
        run.error_message = str(exc)
        run.add_log("ERROR", f"Crawl failed: {exc}")
        logger.error(
            "Crawl failed",
            extra={"source_id": source.id, "error": str(exc)},
            exc_info=True,
        )

    finally:
        run.completed_at = datetime.utcnow()
        run.duration_seconds = (run.completed_at - run.started_at).total_seconds()

        # Save final run state
        db.set("crawl_runs", run_id, run.to_firestore())

        # Update source last_run metadata
        db.update("sources", source.id, {
            "last_run.last_run_at": run.completed_at.isoformat(),
            "last_run.pages_crawled_last_run": run.stats.pages_fetched,
            "last_run.new_opportunities_last_run": run.stats.new_documents,
            "last_run.updated_opportunities_last_run": run.stats.updated_documents,
            "last_run.last_error_at": (
                run.completed_at.isoformat() if run.status == CrawlRunStatus.FAILED else None
            ),
            "last_run.last_error_message": run.error_message,
            "updated_at": datetime.utcnow().isoformat(),
        })

    logger.info(
        "Crawl run complete",
        extra={
            "run_id": run_id,
            "source_id": source.id,
            "status": run.status,
            "pages": run.stats.pages_fetched,
            "new": run.stats.new_documents,
        }
    )
    return run


async def _publish_enrich_request(doc_id: str, source_id: str, settings: Any) -> None:
    """Publish a raw document ID to the enrichment Pub/Sub topic."""
    message = {"raw_document_id": doc_id, "source_id": source_id}

    if not settings.gcp_project_id or not settings.enrich_requests_topic:
        logger.debug("Pub/Sub not configured; skipping publish", extra={"doc_id": doc_id})
        return

    try:
        from google.cloud import pubsub_v1
        publisher = pubsub_v1.PublisherClient()
        topic_path = publisher.topic_path(
            settings.gcp_project_id, settings.enrich_requests_topic
        )
        publisher.publish(topic_path, json.dumps(message).encode())
    except Exception as exc:
        logger.warning("Failed to publish enrich request", extra={"error": str(exc)})


def _detect_doc_type(content_type: str, url: str) -> str:
    ct = (content_type or "").lower()
    url_lower = url.lower()
    if "pdf" in ct or url_lower.endswith(".pdf"):
        return DocumentType.PDF
    if "rss" in ct or "atom" in ct or url_lower.endswith(".rss"):
        return DocumentType.RSS_ENTRY
    if url_lower.endswith(".docx") or url_lower.endswith(".doc"):
        return DocumentType.DOCX
    if url_lower.endswith(".xlsx") or url_lower.endswith(".xls"):
        return DocumentType.XLSX
    return DocumentType.HTML_PAGE
