#!/usr/bin/env bash
# ============================================================
# Build and deploy all services to GCP
# Requires: docker, gcloud, terraform applied
# ============================================================
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:?Set GCP_PROJECT_ID}"
REGION="${GCP_REGION:-us-central1}"
APP_NAME="${APP_NAME:-lindner-bid}"
ENV="${ENVIRONMENT:-prod}"
REGISTRY="${REGION}-docker.pkg.dev/${PROJECT_ID}/${APP_NAME}-${ENV}-images"

TAG="${GITHUB_SHA:-$(git rev-parse --short HEAD 2>/dev/null || echo 'latest')}"

echo "======================================================"
echo " Deploying Lindner Bid Intelligence"
echo " Registry: ${REGISTRY}"
echo " Tag:      ${TAG}"
echo "======================================================"

# Configure docker auth
gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet

build_and_push() {
  local SERVICE="$1"
  local DOCKERFILE="$2"
  local IMAGE="${REGISTRY}/${SERVICE}:${TAG}"
  local LATEST="${REGISTRY}/${SERVICE}:latest"

  echo ""
  echo "Building ${SERVICE}..."
  docker build \
    -f "${DOCKERFILE}" \
    -t "${IMAGE}" \
    -t "${LATEST}" \
    --build-arg BUILDKIT_INLINE_CACHE=1 \
    --cache-from "${LATEST}" \
    . # Build context is repo root

  echo "Pushing ${SERVICE}..."
  docker push "${IMAGE}"
  docker push "${LATEST}"

  echo "${IMAGE}"
}

# Build all services
API_IMAGE=$(build_and_push "api" "apps/api/Dockerfile")
WORKER_IMAGE=$(build_and_push "worker" "apps/worker/Dockerfile")
WEB_IMAGE=$(build_and_push "web" "apps/web/Dockerfile")

echo ""
echo "Applying Terraform with new image tags..."
cd infra/terraform
terraform init -input=false
terraform apply \
  -input=false \
  -auto-approve \
  -var="project_id=${PROJECT_ID}" \
  -var="region=${REGION}" \
  -var="environment=${ENV}" \
  -var="api_image=${API_IMAGE}" \
  -var="worker_image=${WORKER_IMAGE}" \
  -var="web_image=${WEB_IMAGE}" \
  -var="alert_email=${ALERT_EMAIL:-ops@lindnerfacades.com}"

echo ""
echo "======================================================"
echo " Deployment complete!"
echo ""
API_URL=$(terraform output -raw api_url 2>/dev/null || echo "check terraform outputs")
WEB_URL=$(terraform output -raw web_url 2>/dev/null || echo "check terraform outputs")
echo " API: ${API_URL}"
echo " Web: ${WEB_URL}"
echo "======================================================"
