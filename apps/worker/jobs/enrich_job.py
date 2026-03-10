"""
Enrich job - parses raw documents and creates normalized Opportunity records.

Flow:
  1. Pull raw_document_ids from enrich Pub/Sub subscription
  2. Download raw content from GCS
  3. Parse with HTMLParser (or PDFParser for attachments)
  4. Normalize into Opportunity schema
  5. Fingerprint and deduplicate
  6. Save/update Opportunity in Firestore
  7. Save OpportunityVersion for changed opportunities
  8. Publish opportunity_id to score topic
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Any

from lindner_config import get_settings
from lindner_dedupe import Fingerprinter, ChangeDetector, ChangeType
from lindner_logging import get_logger
from lindner_normalizer import Normalizer
from lindner_parser import HTMLParser, AttachmentHandler
from lindner_schemas import OpportunityVersion, OpportunityStatus
from lindner_storage import FirestoreAdapter, GCSAdapter, LocalStorageAdapter

logger = get_logger(__name__)


async def run_enrich() -> None:
    """
    Process all pending raw documents from the Pub/Sub subscription.

    Falls back to processing all unprocessed raw_documents from Firestore
    if Pub/Sub is not configured (local dev mode).
    """
    settings = get_settings()
    db = FirestoreAdapter(project_id=settings.gcp_project_id or None)
    storage = _get_storage(settings)

    html_parser = HTMLParser()
    attachment_handler = AttachmentHandler(enable_ocr=settings.enable_ocr)
    normalizer = Normalizer()
    fingerprinter = Fingerprinter()
    change_detector = ChangeDetector()

    # In local/dev mode: process all unprocessed raw_documents directly
    pending_docs = db.list_all(
        "raw_documents",
        filters=[("opportunity_id", "==", None)],
        limit=200,
    )

    logger.info("Starting enrich job", extra={"pending_docs": len(pending_docs)})

    for raw_doc_data in pending_docs:
        doc_id = raw_doc_data["id"]
        source_id = raw_doc_data.get("source_id", "")

        try:
            await _enrich_document(
                raw_doc_data, doc_id, source_id,
                db, storage, html_parser, attachment_handler,
                normalizer, fingerprinter, change_detector, settings,
            )
        except Exception as exc:
            logger.error(
                "Document enrichment failed",
                extra={"doc_id": doc_id, "error": str(exc)},
                exc_info=True,
            )


async def _enrich_document(
    raw_doc_data: dict,
    doc_id: str,
    source_id: str,
    db: FirestoreAdapter,
    storage: Any,
    html_parser: HTMLParser,
    attachment_handler: AttachmentHandler,
    normalizer: Normalizer,
    fingerprinter: Fingerprinter,
    change_detector: ChangeDetector,
    settings: Any,
) -> None:
    """Process a single raw document into an Opportunity."""
    logger.info("Enriching document", extra={"doc_id": doc_id})

    # Download content from storage
    gcs_path = raw_doc_data.get("gcs_path", "")
    if not gcs_path or not storage.exists(gcs_path):
        logger.warning("Raw document content not found", extra={"doc_id": doc_id, "path": gcs_path})
        return

    content = storage.download_bytes(gcs_path)
    url = raw_doc_data.get("url", "")
    content_type = raw_doc_data.get("content_type", "text/html")

    # Get source metadata
    source_data = db.get("sources", source_id) or {}
    source_name = source_data.get("name", "Unknown Source")
    crawl_run_id = raw_doc_data.get("crawl_run_id", "")

    # Parse content
    doc_type = raw_doc_data.get("document_type", "html_page")
    if "pdf" in doc_type or "pdf" in (content_type or "").lower():
        from lindner_parser import PDFParser
        pdf_result = PDFParser(enable_ocr=settings.enable_ocr).parse(content)
        extracted_text = pdf_result.text
        # Create a mock parsed result for PDF
        from lindner_parser.html_parser import ParsedHTMLResult
        parsed = ParsedHTMLResult(
            title=url.split("/")[-1].replace(".pdf", ""),
            raw_text=extracted_text,
            description=extracted_text[:2000] if extracted_text else "",
        )
    else:
        parsed = html_parser.parse(content.decode("utf-8", errors="replace"), url)

    # Normalize into Opportunity
    opportunity = normalizer.normalize(
        parsed=parsed,
        source_id=source_id,
        source_name=source_name,
        raw_document_id=doc_id,
        crawl_run_id=crawl_run_id,
        source_url=url,
    )

    # Compute fingerprint
    opportunity.content_fingerprint = fingerprinter.compute(opportunity)

    # Check for existing opportunity with same fingerprint
    existing_opps = db.list_all(
        "opportunities",
        filters=[
            ("source_id", "==", source_id),
            ("source_url", "==", url),
        ],
        limit=1,
    )
    existing_opp = existing_opps[0] if existing_opps else None

    change_type = change_detector.detect(opportunity, existing_opp)

    if change_type == ChangeType.DUPLICATE:
        logger.debug("Duplicate opportunity skipped", extra={"url": url})
        # Update last_seen_at on existing
        if existing_opp:
            db.update("opportunities", existing_opp["id"], {
                "last_seen_at": datetime.utcnow().isoformat()
            })
        # Mark raw document as processed
        db.update("raw_documents", doc_id, {"opportunity_id": existing_opp["id"] if existing_opp else None})
        return

    if change_type == ChangeType.UPDATED and existing_opp:
        # Save version snapshot before updating
        version_num = existing_opp.get("version", 1) + 1
        changed_fields = change_detector.find_changed_fields(
            opportunity.model_dump(), existing_opp
        )
        version = OpportunityVersion(
            id=str(uuid.uuid4()),
            opportunity_id=existing_opp["id"],
            version=existing_opp.get("version", 1),
            snapshot=existing_opp,
            change_summary=f"Updated: {', '.join(changed_fields)}",
            changed_fields=changed_fields,
        )
        db.set("opportunity_versions", version.id, version.to_firestore())

        # Update existing opportunity
        opportunity.id = existing_opp["id"]
        opportunity.version = version_num
        opportunity.previous_version_id = version.id
        opportunity.status = OpportunityStatus.UPDATED
        db.set("opportunities", opportunity.id, opportunity.to_firestore())

    else:
        # New opportunity
        opportunity.status = OpportunityStatus.NEW
        db.set("opportunities", opportunity.id, opportunity.to_firestore())

    # Mark raw document as processed
    db.update("raw_documents", doc_id, {"opportunity_id": opportunity.id})

    logger.info(
        "Opportunity created/updated",
        extra={
            "opportunity_id": opportunity.id,
            "change_type": change_type,
            "title": opportunity.title[:80],
        }
    )

    # Publish to score topic
    await _publish_score_request(opportunity.id, settings)


async def _publish_score_request(opportunity_id: str, settings: Any) -> None:
    if not settings.gcp_project_id or not settings.score_requests_topic:
        return
    try:
        from google.cloud import pubsub_v1
        publisher = pubsub_v1.PublisherClient()
        topic_path = publisher.topic_path(settings.gcp_project_id, settings.score_requests_topic)
        publisher.publish(topic_path, json.dumps({"opportunity_id": opportunity_id}).encode())
    except Exception as exc:
        logger.warning("Failed to publish score request", extra={"error": str(exc)})


def _get_storage(settings: Any) -> Any:
    if settings.use_local_storage or not settings.storage_bucket:
        return LocalStorageAdapter(base_path=settings.local_storage_path)
    return GCSAdapter(bucket_name=settings.storage_bucket, project_id=settings.gcp_project_id or None)
