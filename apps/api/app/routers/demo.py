"""Public demo pages served by the API."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse

from app.demo_content import (
    get_catalog,
    render_home_page,
    render_listing_page,
    render_opportunity_page,
)

router = APIRouter(include_in_schema=False)


@router.get("/demo", response_class=HTMLResponse)
@router.get("/demo/", response_class=HTMLResponse)
async def demo_home() -> HTMLResponse:
    """Public landing page for self-hosted demo content."""
    return HTMLResponse(render_home_page())


@router.get("/demo/catalog.json", response_class=JSONResponse)
async def demo_catalog() -> JSONResponse:
    """Machine-readable catalog of the demo pages."""
    return JSONResponse(get_catalog())


@router.get("/demo/listings/{listing_slug}.html", response_class=HTMLResponse)
async def demo_listing(listing_slug: str) -> HTMLResponse:
    """Deterministic listing pages for the crawler."""
    html = render_listing_page(listing_slug)
    if html is None:
        raise HTTPException(status_code=404, detail="Demo listing not found")
    return HTMLResponse(html)


@router.get("/demo/opportunities/{opportunity_slug}.html", response_class=HTMLResponse)
async def demo_opportunity(opportunity_slug: str) -> HTMLResponse:
    """Deterministic opportunity detail pages for the crawler."""
    html = render_opportunity_page(opportunity_slug)
    if html is None:
        raise HTTPException(status_code=404, detail="Demo opportunity not found")
    return HTMLResponse(html)
