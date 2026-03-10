# ============================================================
# Multi-stage build for Lindner Bid Intelligence API
# Result: ~250MB image with Python 3.12 + FastAPI
# ============================================================

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# ---- Dependencies ----
FROM base AS deps

COPY packages/schemas /packages/schemas
COPY packages/config /packages/config
COPY packages/logging /packages/logging
COPY packages/auth /packages/auth
COPY packages/storage /packages/storage
COPY packages/scoring /packages/scoring
COPY packages/ai /packages/ai
COPY apps/api/pyproject.toml /app/

# Install shared packages and runtime dependencies
RUN pip install /packages/schemas /packages/config /packages/logging \
    /packages/auth /packages/storage /packages/scoring /packages/ai && \
    pip install fastapi uvicorn[standard] python-multipart \
    google-cloud-pubsub google-cloud-run pyjwt bcrypt \
    python-json-logger google-cloud-firestore google-cloud-storage \
    google-cloud-secret-manager pydantic-settings

# ---- Runtime ----
FROM base AS runtime

COPY --from=deps /usr/local/lib/python3.12 /usr/local/lib/python3.12
COPY --from=deps /usr/local/bin /usr/local/bin

COPY apps/api/ /app/
COPY packages/schemas /packages/schemas
COPY packages/config /packages/config
COPY packages/logging /packages/logging
COPY packages/auth /packages/auth
COPY packages/storage /packages/storage
COPY packages/scoring /packages/scoring
COPY packages/ai /packages/ai

# Re-install packages in runtime stage
RUN pip install --no-deps /packages/schemas /packages/config /packages/logging \
    /packages/auth /packages/storage /packages/scoring /packages/ai && \
    pip install --no-deps -e /app

# Non-root user for security
RUN useradd -m -u 1001 appuser && chown -R appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
