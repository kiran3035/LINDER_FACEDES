# ruff: noqa: E402

import sys
import logging
import asyncio

logging.basicConfig(level=logging.INFO)

sys.path.insert(0, 'd:\\LINDER_FACEDES\\apps\\worker')

from lindner_config import get_settings
from lindner_storage import FirestoreAdapter, LocalStorageAdapter
from jobs.crawl_job import _crawl_source
from lindner_schemas import Source

settings = get_settings()
db = FirestoreAdapter(project_id=settings.gcp_project_id or None)
# Use local storage since there's no GCS bucket configured
storage = LocalStorageAdapter(base_path=settings.local_storage_path or "/tmp/lindner-storage")

sources = db.list_all("sources")
target_source = next((s for s in sources if "nasa.gov" in s.get("base_url", "")), None)

if target_source:
    source_model = Source.from_firestore(target_source["id"], target_source)
    print(f"Executing crawl for source {source_model.id} - {source_model.name}")
    result = asyncio.run(_crawl_source(source_model, db, storage, settings))
    print(f"Crawl complete: status={result.status}, pages={result.stats.pages_fetched}, new={result.stats.new_documents}")
else:
    print("Could not find NASA demo source in DB - run seed_demo_data.py first.")
