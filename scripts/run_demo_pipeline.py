"""
Seed and execute the deterministic Lindner demo pipeline.

Examples:
  python scripts/run_demo_pipeline.py --local --reset-demo
  python scripts/run_demo_pipeline.py --demo-base-url https://your-api-url --reset-demo
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "apps" / "worker"))

from scripts.seed_demo_data import (  # noqa: E402
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_ADMIN_PASSWORD,
    reset_self_hosted_demo_data,
    seed_demo_data,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the deterministic Lindner demo pipeline")
    parser.add_argument("--local", action="store_true", help="Use Firestore emulator and local storage")
    parser.add_argument("--demo-base-url", default=os.environ.get("DEMO_BASE_URL", ""))
    parser.add_argument("--live-sources", action="store_true", help="Use external live sources instead of self-hosted demo pages")
    parser.add_argument("--reset-demo", action="store_true", help="Delete prior self-hosted demo records before reseeding")
    parser.add_argument("--admin-email", default=DEFAULT_ADMIN_EMAIL)
    parser.add_argument("--admin-password", default=DEFAULT_ADMIN_PASSWORD)
    args = parser.parse_args()

    if args.local:
        os.environ.setdefault("FIRESTORE_EMULATOR_HOST", "localhost:8080")
        os.environ.setdefault("USE_LOCAL_STORAGE", "true")
        os.environ.setdefault("LOCAL_STORAGE_PATH", str(ROOT / ".demo-storage"))
        os.environ.setdefault("LOG_FORMAT", "text")
        os.environ.setdefault("LOG_LEVEL", "INFO")
    if args.demo_base_url:
        os.environ["DEMO_BASE_URL"] = args.demo_base_url

    use_live_sources = bool(args.live_sources or (not args.local and not args.demo_base_url))

    if args.reset_demo and not use_live_sources:
        deleted = reset_self_hosted_demo_data()
        print("Reset prior self-hosted demo records:")
        for collection, count in deleted.items():
            print(f"  - {collection}: {count}")

    result = seed_demo_data(
        local=args.local,
        admin_email=args.admin_email,
        admin_password=args.admin_password,
        demo_base_url=args.demo_base_url,
        use_live_sources=use_live_sources,
    )

    asyncio.run(_run_jobs(result["source_ids"]))
    _print_summary(result)


async def _run_jobs(source_ids: list[str]) -> None:
    from jobs.crawl_job import run_crawl
    from jobs.enrich_job import run_enrich
    from jobs.score_job import run_score

    for source_id in source_ids:
        await run_crawl(source_id=source_id)
    await run_enrich()
    await run_score()


def _print_summary(seed_result: dict[str, object]) -> None:
    from lindner_storage import FirestoreAdapter

    db = FirestoreAdapter()
    opportunities = db.list_all(
        "opportunities",
        order_by="match_score",
        direction="DESCENDING",
        limit=10,
    )

    print("\n==============================")
    print(" Demo pipeline complete")
    print("==============================")
    print(f" Login: {seed_result['admin_email']}")
    print(f" Password: {seed_result['admin_password']}")
    print(f" Source mode: {seed_result['source_mode']}")
    print(f" Opportunities created: {len(opportunities)}")

    if opportunities:
        print("\nTop opportunities:")
        for opp in opportunities[:5]:
            score = opp.get("match_score")
            value = opp.get("estimated_value")
            value_text = f"${value:,.0f}" if isinstance(value, (int, float)) else "n/a"
            print(
                f"  - {opp.get('title')} | score={score if score is not None else 'n/a'} | "
                f"priority={opp.get('match_priority') or 'n/a'} | due={opp.get('due_date') or 'n/a'} | "
                f"value={value_text}"
            )

    if seed_result["source_mode"] == "self_hosted":
        base_url = (os.environ.get("DEMO_BASE_URL") or ("http://localhost:8000" if os.environ.get("USE_LOCAL_STORAGE") == "true" else "")).rstrip("/")
        if base_url:
            print("\nDemo pages:")
            print(f"  - {base_url}/demo")
            print(f"  - {base_url}/demo/listings/public-sector.html")
            print(f"  - {base_url}/demo/listings/private-development.html")

    if os.environ.get("USE_LOCAL_STORAGE") == "true":
        print("\nLocal dashboard:")
        print("  - http://localhost:3000/login")
        print("  - http://localhost:8000/docs")


if __name__ == "__main__":
    main()
