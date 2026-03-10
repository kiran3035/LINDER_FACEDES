"""Lindner Bid Intelligence API application factory."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from lindner_config import get_settings
from lindner_logging import configure_logging, get_logger

from .core.middleware import RequestLoggingMiddleware
from .routers import auth, sources, opportunities, matches, reviews, settings, alerts, crawls, demo

logger = get_logger(__name__)


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns a fully configured app instance with:
      - CORS middleware
      - Request logging middleware
      - All API routers mounted
      - OpenAPI documentation
    """
    cfg = get_settings()
    configure_logging(level=cfg.log_level, fmt=cfg.log_format)

    app = FastAPI(
        title="Lindner Bid Intelligence API",
        description=(
            "Backend API for the Lindner Facades bid intelligence platform. "
            "Provides endpoints for source management, opportunity retrieval, "
            "match results, analyst reviews, and system configuration."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # --- Middleware ---
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.api_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)

    # --- Routers ---
    api_prefix = "/api/v1"
    app.include_router(auth.router, prefix=api_prefix, tags=["auth"])
    app.include_router(sources.router, prefix=api_prefix, tags=["sources"])
    app.include_router(opportunities.router, prefix=api_prefix, tags=["opportunities"])
    app.include_router(matches.router, prefix=api_prefix, tags=["matches"])
    app.include_router(reviews.router, prefix=api_prefix, tags=["reviews"])
    app.include_router(settings.router, prefix=api_prefix, tags=["settings"])
    app.include_router(alerts.router, prefix=api_prefix, tags=["alerts"])
    app.include_router(crawls.router, prefix=api_prefix, tags=["crawls"])
    app.include_router(demo.router)

    @app.get("/health", tags=["health"])
    async def health_check() -> dict:
        return {"status": "ok", "service": "lindner-bid-api"}

    @app.get("/", tags=["health"])
    async def root() -> dict:
        return {"service": "Lindner Bid Intelligence API", "docs": "/docs"}

    logger.info("API application created", extra={"environment": cfg.environment})
    return app
