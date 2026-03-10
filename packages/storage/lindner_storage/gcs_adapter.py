"""
Google Cloud Storage adapter for raw artifacts.

Path conventions:
  snapshots/{source_id}/{crawl_run_id}/{url_hash}.html  - HTML page snapshots
  attachments/{source_id}/{opportunity_id}/{filename}   - Downloaded attachments
  exports/{date}/{filename}                             - Data exports
"""

from __future__ import annotations

import datetime
import hashlib

from google.cloud import storage

from lindner_logging import get_logger

logger = get_logger(__name__)


class GCSAdapter:
    """Wrapper around google-cloud-storage with signed URL support."""

    def __init__(self, bucket_name: str, project_id: str | None = None) -> None:
        self._client = storage.Client(project=project_id)
        self._bucket = self._client.bucket(bucket_name)
        self._bucket_name = bucket_name
        logger.info("GCS adapter initialized", extra={"bucket": bucket_name})

    def upload_bytes(
        self,
        content: bytes,
        gcs_path: str,
        content_type: str = "application/octet-stream",
        metadata: dict[str, str] | None = None,
    ) -> str:
        """
        Upload raw bytes to GCS.

        Returns:
            Full GCS URI (gs://bucket/path)
        """
        blob = self._bucket.blob(gcs_path)
        if metadata:
            blob.metadata = metadata
        blob.upload_from_string(content, content_type=content_type)
        gcs_uri = f"gs://{self._bucket_name}/{gcs_path}"
        logger.debug("Uploaded to GCS", extra={"path": gcs_path, "size": len(content)})
        return gcs_uri

    def upload_text(self, text: str, gcs_path: str, encoding: str = "utf-8") -> str:
        """Upload text content to GCS as UTF-8."""
        return self.upload_bytes(
            text.encode(encoding),
            gcs_path,
            content_type="text/html; charset=utf-8",
        )

    def download_bytes(self, gcs_path: str) -> bytes:
        """Download raw bytes from GCS."""
        blob = self._bucket.blob(gcs_path)
        return blob.download_as_bytes()

    def download_text(self, gcs_path: str, encoding: str = "utf-8") -> str:
        """Download text content from GCS."""
        return self.download_bytes(gcs_path).decode(encoding)

    def exists(self, gcs_path: str) -> bool:
        """Check if a blob exists in GCS."""
        return self._bucket.blob(gcs_path).exists()

    def delete(self, gcs_path: str) -> None:
        """Delete a blob from GCS."""
        blob = self._bucket.blob(gcs_path)
        if blob.exists():
            blob.delete()

    def generate_signed_url(
        self,
        gcs_path: str,
        expiration_minutes: int = 60,
    ) -> str:
        """
        Generate a time-limited signed URL for secure file access.

        Use this instead of making buckets public.
        """
        blob = self._bucket.blob(gcs_path)
        url = blob.generate_signed_url(
            expiration=datetime.timedelta(minutes=expiration_minutes),
            method="GET",
            version="v4",
        )
        return url

    def list_blobs(self, prefix: str) -> list[str]:
        """List all blob paths with the given prefix."""
        blobs = self._client.list_blobs(self._bucket_name, prefix=prefix)
        return [blob.name for blob in blobs]

    # -------------------------------------------------------------------------
    # Path builders
    # -------------------------------------------------------------------------

    @staticmethod
    def snapshot_path(source_id: str, crawl_run_id: str, url: str) -> str:
        """Deterministic GCS path for an HTML snapshot."""
        url_hash = hashlib.sha256(url.encode()).hexdigest()[:16]
        return f"snapshots/{source_id}/{crawl_run_id}/{url_hash}.html"

    @staticmethod
    def attachment_path(source_id: str, opportunity_id: str, filename: str) -> str:
        """GCS path for a downloaded attachment."""
        safe_name = filename.replace("/", "_").replace("..", "")
        return f"attachments/{source_id}/{opportunity_id}/{safe_name}"

    @staticmethod
    def export_path(export_type: str, filename: str) -> str:
        """GCS path for data exports."""
        date_str = datetime.datetime.utcnow().strftime("%Y/%m/%d")
        return f"exports/{date_str}/{export_type}/{filename}"
