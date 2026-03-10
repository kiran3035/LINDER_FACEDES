"""
Lindner Bid Intelligence API - FastAPI application entrypoint.

Starts the ASGI app with Uvicorn.
"""

import uvicorn
from app import create_app

app = create_app()

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        log_config=None,  # Use our structured logger
        access_log=False,  # Logged via middleware
    )
