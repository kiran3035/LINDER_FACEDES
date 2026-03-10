#!/usr/bin/env bash
# ============================================================
# Bootstrap GCP project for Lindner Bid Intelligence
# Run ONCE on a clean GCP project before terraform apply
# ============================================================
set -euo pipefail

# --- Config ---
PROJECT_ID="${GCP_PROJECT_ID:?Set GCP_PROJECT_ID}"
REGION="${GCP_REGION:-us-central1}"
BILLING_ACCOUNT="${BILLING_ACCOUNT:-}"
TFSTATE_BUCKET="${PROJECT_ID}-tfstate"

echo "======================================================"
echo " Lindner Bid Intelligence - GCP Bootstrap"
echo " Project: ${PROJECT_ID}"
echo " Region:  ${REGION}"
echo "======================================================"

# 1. Set project
gcloud config set project "${PROJECT_ID}"

# 2. Enable billing (if billing account provided)
if [[ -n "${BILLING_ACCOUNT}" ]]; then
  echo "Linking billing account..."
  gcloud billing projects link "${PROJECT_ID}" --billing-account="${BILLING_ACCOUNT}"
fi

# 3. Enable APIs needed for bootstrap (Terraform will enable the rest)
echo "Enabling core GCP APIs..."
gcloud services enable \
  cloudresourcemanager.googleapis.com \
  iam.googleapis.com \
  storage.googleapis.com \
  artifactregistry.googleapis.com \
  --project="${PROJECT_ID}"

# 4. Create Terraform state bucket
echo "Creating Terraform state bucket..."
if ! gsutil ls -p "${PROJECT_ID}" "gs://${TFSTATE_BUCKET}" > /dev/null 2>&1; then
  gsutil mb -p "${PROJECT_ID}" -l "${REGION}" "gs://${TFSTATE_BUCKET}"
  gsutil versioning set on "gs://${TFSTATE_BUCKET}"
  echo "Created: gs://${TFSTATE_BUCKET}"
else
  echo "Bucket already exists: gs://${TFSTATE_BUCKET}"
fi

# 5. Create Artifact Registry repo (needed before building images)
echo "Creating Artifact Registry repository..."
gcloud artifacts repositories create "lindner-bid-prod-images" \
  --repository-format=docker \
  --location="${REGION}" \
  --description="Lindner Bid Intelligence Docker images" \
  --project="${PROJECT_ID}" 2>/dev/null || echo "Repository already exists"

# 6. Configure Docker auth for Artifact Registry
gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet

echo ""
echo "======================================================"
echo " Bootstrap complete!"
echo ""
echo " Next steps:"
echo " 1. Update infra/terraform/versions.tf to enable GCS backend"
echo "    bucket = \"${TFSTATE_BUCKET}\""
echo " 2. Run: cd infra/terraform && terraform init"
echo " 3. Run: terraform plan -var=\"project_id=${PROJECT_ID}\" -var=\"alert_email=your@email.com\""
echo " 4. Run: terraform apply"
echo " 5. Run: scripts/create_secret.sh to populate secrets"
echo " 6. Run: scripts/deploy_all.sh to build and deploy"
echo "======================================================"
