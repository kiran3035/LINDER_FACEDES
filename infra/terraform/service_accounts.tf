# =============================================================================
# Service Accounts - Least privilege per service
# =============================================================================

resource "google_service_account" "api" {
  account_id   = "${local.name_prefix}-api"
  display_name = "Lindner Bid Intelligence API"
  description  = "Service account for the FastAPI backend Cloud Run service"
}

resource "google_service_account" "worker" {
  account_id   = "${local.name_prefix}-worker"
  display_name = "Lindner Bid Intelligence Worker"
  description  = "Service account for crawler/scorer Cloud Run Jobs"
}

resource "google_service_account" "web" {
  account_id   = "${local.name_prefix}-web"
  display_name = "Lindner Bid Intelligence Web"
  description  = "Service account for the Next.js frontend Cloud Run service"
}

resource "google_service_account" "scheduler" {
  account_id   = "${local.name_prefix}-scheduler"
  display_name = "Lindner Bid Scheduler Invoker"
  description  = "Service account used by Cloud Scheduler to trigger jobs"
}
