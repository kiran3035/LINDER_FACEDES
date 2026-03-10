"""FastAPI dependency injection providers."""

from __future__ import annotations


from lindner_config import get_settings
from lindner_storage import FirestoreAdapter, GCSAdapter, LocalStorageAdapter

_firestore: FirestoreAdapter | None = None
_storage = None


def get_firestore() -> FirestoreAdapter:
    """Return shared Firestore adapter (singleton per process)."""
    global _firestore
    if _firestore is None:
        settings = get_settings()
        _firestore = FirestoreAdapter(project_id=settings.gcp_project_id or None)
    return _firestore


def get_storage():
    """Return shared storage adapter (GCS or local)."""
    global _storage
    if _storage is None:
        settings = get_settings()
        if settings.use_local_storage or not settings.storage_bucket:
            _storage = LocalStorageAdapter(base_path=settings.local_storage_path)
        else:
            _storage = GCSAdapter(
                bucket_name=settings.storage_bucket,
                project_id=settings.gcp_project_id or None,
            )
    return _storage
