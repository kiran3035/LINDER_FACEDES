# ============================================================
# Multi-stage build for Lindner Bid Intelligence Worker
# Used for all Cloud Run Jobs (crawl, enrich, score, digest)
# ============================================================

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# System deps (lxml needs libxml2)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libxml2-dev \
    libxslt-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# ---- Dependencies ----
FROM base AS deps

COPY packages/ /packages/
COPY apps/worker/pyproject.toml /app/

# Install all shared packages
RUN pip install \
    /packages/schemas \
    /packages/config \
    /packages/logging \
    /packages/storage \
    /packages/connectors \
    /packages/parser \
    /packages/normalizer \
    /packages/dedupe \
    /packages/scoring \
    /packages/ai \
    /packages/alerts && \
    # Core deps
    pip install \
    google-cloud-pubsub \
    google-cloud-firestore \
    google-cloud-storage \
    google-cloud-secret-manager \
    httpx \
    feedparser \
    beautifulsoup4 \
    lxml \
    trafilatura \
    python-dateutil \
    tenacity \
    protego \
    scikit-learn \
    "pdfminer.six" \
    python-json-logger \
    pydantic-settings

# ---- Runtime ----
FROM base AS runtime

COPY --from=deps /usr/local/lib/python3.12 /usr/local/lib/python3.12
COPY --from=deps /usr/local/bin /usr/local/bin

COPY packages/ /packages/
COPY apps/worker/ /app/

RUN pip install --no-deps \
    /packages/schemas \
    /packages/config \
    /packages/logging \
    /packages/storage \
    /packages/connectors \
    /packages/parser \
    /packages/normalizer \
    /packages/dedupe \
    /packages/scoring \
    /packages/ai \
    /packages/alerts

# Non-root user
RUN useradd -m -u 1001 appuser && chown -R appuser /app
USER appuser

WORKDIR /app

# Default: show help. Override in Cloud Run Job args.
CMD ["python", "-m", "jobs.entrypoint", "--help"]
