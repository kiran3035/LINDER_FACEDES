#!/usr/bin/env bash
# ============================================================
# Populate Secret Manager with runtime secrets
# Run after terraform apply
# ============================================================
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:?Set GCP_PROJECT_ID}"
APP_NAME="${APP_NAME:-lindner-bid}"
ENV="${ENVIRONMENT:-prod}"
PREFIX="${APP_NAME}-${ENV}"

echo "Creating secrets for project: ${PROJECT_ID}"
echo "Prefix: ${PREFIX}"
echo ""

# Helper function
create_secret() {
  local SECRET_ID="$1"
  local VALUE="$2"

  FULL_ID="${PREFIX}-${SECRET_ID}"

  # Create the secret resource if it doesn't exist
  gcloud secrets create "${FULL_ID}" \
    --replication-policy="automatic" \
    --project="${PROJECT_ID}" 2>/dev/null || true

  # Add a new version
  echo -n "${VALUE}" | gcloud secrets versions add "${FULL_ID}" \
    --data-file=- \
    --project="${PROJECT_ID}"

  echo "Secret created: ${FULL_ID}"
}

# --- JWT Secret Key (generate random 64-char key) ---
JWT_SECRET=$(openssl rand -hex 32)
create_secret "jwt-secret-key" "${JWT_SECRET}"

# --- Admin Password ---
read -rsp "Enter admin password for initial admin account: " ADMIN_PASSWORD
echo ""

# Hash the password with Python bcrypt
ADMIN_HASH=$(python3 -c "
import bcrypt, sys
pwd = '${ADMIN_PASSWORD}'.encode()
hashed = bcrypt.hashpw(pwd, bcrypt.gensalt(rounds=12))
print(hashed.decode())
")
create_secret "admin-password" "${ADMIN_HASH}"

# --- SMTP Password (optional) ---
read -rsp "Enter SMTP password (leave blank to skip): " SMTP_PASSWORD
echo ""
if [[ -n "${SMTP_PASSWORD}" ]]; then
  create_secret "smtp-password" "${SMTP_PASSWORD}"
else
  create_secret "smtp-password" "NOT_CONFIGURED"
  echo "SMTP password not configured - will use console notifier"
fi

# --- Internal API Key ---
API_KEY=$(openssl rand -hex 24)
create_secret "api-key-internal" "${API_KEY}"

echo ""
echo "======================================================"
echo " Secrets created successfully."
echo " JWT Secret: ${JWT_SECRET:0:8}... (first 8 chars shown)"
echo ""
echo " IMPORTANT: Store your admin password securely."
echo " Run scripts/seed_demo_data.py to create the admin user."
echo "======================================================"
