"""
Seed demo data into Firestore.

Default behavior:
  - Local mode seeds self-hosted demo sources at http://localhost:8000/demo/*
  - Cloud mode uses live public sources unless --demo-base-url is provided

Examples:
  python scripts/seed_demo_data.py --local
  python scripts/seed_demo_data.py --local --reset-demo
  python scripts/seed_demo_data.py --demo-base-url https://your-api-url
  python scripts/seed_demo_data.py --live-sources
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DEFAULT_ADMIN_EMAIL = "admin@lindnerfacades.com"
DEFAULT_ADMIN_PASSWORD = "LindnerDemo#2026"

SELF_HOSTED_DEMO_SOURCE_IDS = (
    "demo-source-public-sector",
    "demo-source-private-development",
)


def seed_demo_data(
    *,
    local: bool = False,
    admin_email: str = DEFAULT_ADMIN_EMAIL,
    admin_password: str = DEFAULT_ADMIN_PASSWORD,
    demo_base_url: str = "",
    use_live_sources: bool = False,
) -> dict[str, Any]:
    """Seed the admin user, interest profile, and demo sources."""
    if local:
        os.environ["FIRESTORE_EMULATOR_HOST"] = os.environ.get(
            "FIRESTORE_EMULATOR_HOST", "localhost:8080"
        )
        os.environ["USE_LOCAL_STORAGE"] = "true"

    from lindner_auth import hash_password
    from lindner_schemas import (
        CrawlPolicy,
        InterestProfile,
        RateLimitPolicy,
        Source,
        SourceType,
    )
    from lindner_storage import FirestoreAdapter

    db = FirestoreAdapter()
    normalized_email = admin_email.lower().strip()
    existing_user = db.get_user_by_email(normalized_email)
    user_id = existing_user["id"] if existing_user else "demo-admin-user"

    admin = {
        "id": user_id,
        "email": normalized_email,
        "display_name": "Demo Admin",
        "role": "admin",
        "password_hash": hash_password(admin_password),
        "email_notifications": True,
        "digest_recipient": True,
        "urgent_alerts": True,
        "active": True,
        "created_at": existing_user.get("created_at") if existing_user else datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }
    db.set("users", user_id, admin)

    profile = InterestProfile()
    db.save_interest_profile(profile.to_firestore())

    if not use_live_sources:
        effective_demo_base_url = (demo_base_url or ("http://localhost:8000" if local else "")).rstrip("/")
        if not effective_demo_base_url:
            raise ValueError(
                "Self-hosted demo sources require --demo-base-url when not running in --local mode."
            )
        sources = _build_self_hosted_sources(
            Source,
            SourceType,
            CrawlPolicy,
            RateLimitPolicy,
            effective_demo_base_url,
        )
        source_mode = "self_hosted"
    else:
        sources = _build_live_sources(Source, SourceType)
        source_mode = "live"

    for source in sources:
        db.set("sources", source.id, source.to_firestore())

    db.set(
        "settings",
        "system",
        {
            "platform_version": "1.1.0-demo",
            "initialized_at": datetime.utcnow().isoformat(),
            "initialized_by": "seed_demo_data.py",
            "source_mode": source_mode,
        },
    )

    return {
        "admin_email": normalized_email,
        "admin_password": admin_password,
        "source_mode": source_mode,
        "source_ids": [source.id for source in sources],
    }


def reset_self_hosted_demo_data() -> dict[str, int]:
    """Delete self-hosted demo records so a presentation can start clean."""
    from lindner_storage import FirestoreAdapter

    db = FirestoreAdapter()
    source_ids = set(SELF_HOSTED_DEMO_SOURCE_IDS)
    deleted: dict[str, int] = {}

    opportunity_ids = {
        doc["id"]
        for doc in db.list_all("opportunities")
        if doc.get("source_id") in source_ids
    }
    raw_document_ids = {
        doc["id"]
        for doc in db.list_all("raw_documents")
        if doc.get("source_id") in source_ids
    }
    crawl_run_ids = {
        doc["id"]
        for doc in db.list_all("crawl_runs")
        if doc.get("source_id") in source_ids
    }
    review_ids = {
        doc["id"]
        for doc in db.list_all("analyst_reviews")
        if doc.get("opportunity_id") in opportunity_ids
    }
    version_ids = {
        doc["id"]
        for doc in db.list_all("opportunity_versions")
        if doc.get("opportunity_id") in opportunity_ids
    }
    match_ids = {
        doc["id"]
        for doc in db.list_all("matches")
        if doc.get("opportunity_id") in opportunity_ids or doc.get("id") in opportunity_ids
    }
    alert_ids = {
        doc["id"]
        for doc in db.list_all("alerts")
        if any(opp_id in opportunity_ids for opp_id in doc.get("opportunity_ids") or [])
    }

    delete_plan = {
        "alerts": alert_ids,
        "analyst_reviews": review_ids,
        "matches": match_ids,
        "opportunity_versions": version_ids,
        "opportunities": opportunity_ids,
        "raw_documents": raw_document_ids,
        "crawl_runs": crawl_run_ids,
        "sources": source_ids,
    }

    for collection, ids in delete_plan.items():
        count = 0
        for doc_id in ids:
            existing = db.get(collection, doc_id)
            if existing is None:
                continue
            db.delete(collection, doc_id)
            count += 1
        deleted[collection] = count

    return deleted


def _build_self_hosted_sources(Source, SourceType, CrawlPolicy, RateLimitPolicy, demo_base_url: str) -> list[Any]:
    return [
        Source(
            id="demo-source-public-sector",
            name="Lindner Demo - Public Sector Board",
            source_type=SourceType.HTML_LISTING,
            base_url=f"{demo_base_url}/demo/listings/public-sector.html",
            description="Self-hosted public sector facade opportunities for deterministic demos.",
            trust_level=9,
            tags=["demo", "public", "facade"],
            notes="Seeded demo source hosted by the API itself.",
            created_by="seed_demo_data.py",
            crawl_policy=CrawlPolicy(
                max_pages_per_run=8,
                allowed_path_patterns=[r"/demo/opportunities/"],
                check_robots_txt=False,
            ),
            rate_limit_policy=RateLimitPolicy(
                requests_per_minute=60,
                delay_between_requests_seconds=0.5,
                max_concurrent_requests=1,
                respect_crawl_delay=False,
            ),
        ),
        Source(
            id="demo-source-private-development",
            name="Lindner Demo - Private Development Feed",
            source_type=SourceType.HTML_LISTING,
            base_url=f"{demo_base_url}/demo/listings/private-development.html",
            description="Self-hosted private development projects with high-fit and low-fit examples.",
            trust_level=8,
            tags=["demo", "private", "development"],
            notes="Seeded demo source hosted by the API itself.",
            created_by="seed_demo_data.py",
            crawl_policy=CrawlPolicy(
                max_pages_per_run=8,
                allowed_path_patterns=[r"/demo/opportunities/"],
                check_robots_txt=False,
            ),
            rate_limit_policy=RateLimitPolicy(
                requests_per_minute=60,
                delay_between_requests_seconds=0.5,
                max_concurrent_requests=1,
                respect_crawl_delay=False,
            ),
        ),
    ]


def _build_live_sources(Source, SourceType) -> list[Any]:
    return [
        Source(
            id="live-source-sam",
            name="SAM.gov Opportunities",
            source_type=SourceType.HTML_LISTING,
            base_url="https://sam.gov/search/?index=opp&sort=-modifiedDate&sfm[status][is_active]=true&sfm[naics][0]=238170",
            description="Federal procurement opportunities - NAICS 238170 (Glazing Contractors).",
            trust_level=9,
            tags=["federal", "government", "glazing"],
            notes="Live public site. Less reliable for demos than self-hosted demo sources.",
            created_by="seed_demo_data.py",
        ),
        Source(
            id="live-source-demandstar",
            name="DemandStar",
            source_type=SourceType.HTML_LISTING,
            base_url="https://network.demandstar.com/opportunities",
            description="State and local government bid opportunities.",
            trust_level=8,
            tags=["municipal", "state", "construction"],
            notes="Live public site. Less reliable for demos than self-hosted demo sources.",
            created_by="seed_demo_data.py",
        ),
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed demo data")
    parser.add_argument("--local", action="store_true", help="Use Firestore emulator and local storage")
    parser.add_argument("--admin-email", default=DEFAULT_ADMIN_EMAIL)
    parser.add_argument("--admin-password", default=DEFAULT_ADMIN_PASSWORD)
    parser.add_argument(
        "--demo-base-url",
        default=os.environ.get("DEMO_BASE_URL", ""),
        help="Base URL for the self-hosted demo pages, for example https://api.example.com",
    )
    parser.add_argument(
        "--live-sources",
        action="store_true",
        help="Seed external live websites instead of the self-hosted demo pages",
    )
    parser.add_argument(
        "--reset-demo",
        action="store_true",
        help="Delete self-hosted demo runs, raw docs, matches, and opportunities before reseeding",
    )
    args = parser.parse_args()

    use_live_sources = bool(args.live_sources or (not args.local and not args.demo_base_url))

    if args.reset_demo and not use_live_sources:
        deleted = reset_self_hosted_demo_data()
        print("Deleted prior self-hosted demo records:")
        for collection, count in deleted.items():
            print(f"  - {collection}: {count}")

    result = seed_demo_data(
        local=args.local,
        admin_email=args.admin_email,
        admin_password=args.admin_password,
        demo_base_url=args.demo_base_url,
        use_live_sources=use_live_sources,
    )

    print("\n==============================")
    print(" Demo data seeded successfully")
    print("==============================")
    print(f" Login: {result['admin_email']}")
    print(f" Password: {result['admin_password']}")
    print(f" Source mode: {result['source_mode']}")
    if result["source_mode"] == "self_hosted":
        print(" Demo pages:")
        print("  - /demo")
        print("  - /demo/listings/public-sector.html")
        print("  - /demo/listings/private-development.html")


if __name__ == "__main__":
    main()
