"""
Local filesystem storage adapter for development without GCS.

Mirrors the GCSAdapter interface so code can run locally
without any cloud credentials.
"""

from __future__ import annotations

import hashlib
import datetime
from pathlib import Path

from lindner_logging import get_logger

logger = get_logger(__name__)


class LocalStorageAdapter:
    """Local filesystem replacement for GCSAdapter in development."""

    def __init__(self, base_path: str = "/tmp/lindner-storage") -> None:
        self._base = Path(base_path)
        self._base.mkdir(parents=True, exist_ok=True)
        logger.info("Local storage adapter initialized", extra={"base_path": str(self._base)})

    def _full_path(self, gcs_path: str) -> Path:
        # Prevent path traversal
        safe = gcs_path.lstrip("/").replace("..", "")
        return self._base / safe

    def upload_bytes(
        self,
        content: bytes,
        gcs_path: str,
        content_type: str = "application/octet-stream",
        metadata: dict[str, str] | None = None,
    ) -> str:
        path = self._full_path(gcs_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        logger.debug("Saved locally", extra={"path": str(path)})
        return f"local://{gcs_path}"

    def upload_text(self, text: str, gcs_path: str, encoding: str = "utf-8") -> str:
        return self.upload_bytes(text.encode(encoding), gcs_path)

    def download_bytes(self, gcs_path: str) -> bytes:
        return self._full_path(gcs_path).read_bytes()

    def download_text(self, gcs_path: str, encoding: str = "utf-8") -> str:
        return self.download_bytes(gcs_path).decode(encoding)

    def exists(self, gcs_path: str) -> bool:
        return self._full_path(gcs_path).exists()

    def delete(self, gcs_path: str) -> None:
        path = self._full_path(gcs_path)
        if path.exists():
            path.unlink()

    def generate_signed_url(self, gcs_path: str, expiration_minutes: int = 60) -> str:
        """Return a local file:// URL for development."""
        return f"file://{self._full_path(gcs_path)}"

    def list_blobs(self, prefix: str) -> list[str]:
        search_root = self._full_path(prefix)
        if not search_root.exists():
            return []
        return [
            str(p.relative_to(self._base))
            for p in search_root.rglob("*")
            if p.is_file()
        ]

    # Path builders (identical to GCSAdapter)
    @staticmethod
    def snapshot_path(source_id: str, crawl_run_id: str, url: str) -> str:
        url_hash = hashlib.sha256(url.encode()).hexdigest()[:16]
        return f"snapshots/{source_id}/{crawl_run_id}/{url_hash}.html"

    @staticmethod
    def attachment_path(source_id: str, opportunity_id: str, filename: str) -> str:
        safe_name = filename.replace("/", "_").replace("..", "")
        return f"attachments/{source_id}/{opportunity_id}/{safe_name}"

    @staticmethod
    def export_path(export_type: str, filename: str) -> str:
        date_str = datetime.datetime.utcnow().strftime("%Y/%m/%d")
        return f"exports/{date_str}/{export_type}/{filename}"
