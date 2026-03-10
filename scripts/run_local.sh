#!/usr/bin/env bash
# ============================================================
# Run the full stack locally using docker-compose
# No GCP credentials required in development mode
# ============================================================
set -euo pipefail

echo "Starting Lindner Bid Intelligence locally..."
echo ""

# Check .env exists
if [[ ! -f ".env" ]]; then
  echo "No .env file found. Copying from .env.example..."
  cp .env.example .env
  echo "Edit .env with your settings before running."
fi

# Start with docker-compose
docker compose up --build "$@"
