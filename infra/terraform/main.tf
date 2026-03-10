# =============================================================================
# Lindner Bid Intelligence Platform - Main Terraform Configuration
# Region: us-central1 (best free-tier coverage)
# Cost profile: ~$0/month at demo scale using always-free tiers
# =============================================================================

locals {
  name_prefix = "${var.app_name}-${var.environment}"
  common_labels = {
    app         = var.app_name
    environment = var.environment
    managed-by  = "terraform"
  }

  # Service account emails (referenced across modules)
  api_sa_email    = google_service_account.api.email
  worker_sa_email = google_service_account.worker.email
  web_sa_email    = google_service_account.web.email
}

# Enable required GCP APIs
resource "google_project_service" "apis" {
  for_each = toset([
    "run.googleapis.com",
    "firestore.googleapis.com",
    "storage.googleapis.com",
    "pubsub.googleapis.com",
    "cloudscheduler.googleapis.com",
    "secretmanager.googleapis.com",
    "artifactregistry.googleapis.com",
    "cloudbuild.googleapis.com",
    "logging.googleapis.com",
    "monitoring.googleapis.com",
    "billingbudgets.googleapis.com",
    "iam.googleapis.com",
    "cloudresourcemanager.googleapis.com",
  ])

  project                    = var.project_id
  service                    = each.value
  disable_dependent_services = false
  disable_on_destroy         = false
}
