"""
Worker entrypoint - routes to the appropriate job based on --job argument.

Used as CMD in the Dockerfile:
  python -m jobs.entrypoint --job crawl
  python -m jobs.entrypoint --job enrich
  python -m jobs.entrypoint --job score
  python -m jobs.entrypoint --job digest
"""

from __future__ import annotations

import argparse
import asyncio
import sys

from lindner_config import get_settings
from lindner_logging import configure_logging, get_logger


def main() -> None:
    parser = argparse.ArgumentParser(description="Lindner Bid Intelligence Worker")
    parser.add_argument(
        "--job",
        required=True,
        choices=["crawl", "enrich", "score", "digest"],
        help="Job type to run",
    )
    parser.add_argument(
        "--source-id",
        default=None,
        help="Specific source ID to crawl (crawl job only)",
    )
    args = parser.parse_args()

    settings = get_settings()
    configure_logging(level=settings.log_level, fmt=settings.log_format)
    logger = get_logger(__name__)

    logger.info("Worker starting", extra={"job": args.job, "environment": settings.environment})

    try:
        if args.job == "crawl":
            from jobs.crawl_job import run_crawl
            asyncio.run(run_crawl(source_id=args.source_id))

        elif args.job == "enrich":
            from jobs.enrich_job import run_enrich
            asyncio.run(run_enrich())

        elif args.job == "score":
            from jobs.score_job import run_score
            asyncio.run(run_score())

        elif args.job == "digest":
            from jobs.digest_job import run_digest
            run_digest()

        logger.info("Worker completed successfully", extra={"job": args.job})
        sys.exit(0)

    except Exception as exc:
        logger.error(
            "Worker failed with exception",
            extra={"job": args.job, "error": str(exc)},
            exc_info=True,
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
