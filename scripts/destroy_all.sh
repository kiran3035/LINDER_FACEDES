#!/usr/bin/env bash
# ============================================================
# DESTRUCTIVE: Destroys all GCP resources for this project
# Run only when you want to completely tear down the platform
# ============================================================
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:?Set GCP_PROJECT_ID}"
REGION="${GCP_REGION:-us-central1}"

echo "======================================================"
echo " WARNING: This will DESTROY all Lindner Bid Intelligence"
echo " GCP resources in project: ${PROJECT_ID}"
echo "======================================================"
echo ""
read -rp "Type 'destroy-lindner-bid' to confirm: " CONFIRM

if [[ "${CONFIRM}" != "destroy-lindner-bid" ]]; then
  echo "Cancelled."
  exit 0
fi

echo ""
echo "Destroying Terraform resources..."
cd infra/terraform
terraform destroy \
  -input=false \
  -auto-approve \
  -var="project_id=${PROJECT_ID}" \
  -var="region=${REGION}" \
  -var="alert_email=destroy@example.com"

echo ""
echo "Resources destroyed. Terraform state bucket must be deleted manually:"
echo "  gsutil rm -r gs://${PROJECT_ID}-tfstate"
echo ""
echo "Done."
