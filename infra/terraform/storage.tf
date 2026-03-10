# =============================================================================
# Cloud Storage - Raw artifacts, HTML snapshots, attachments
# Free tier: 5GB standard storage in us-central1
# =============================================================================

resource "google_storage_bucket" "raw_artifacts" {
  name          = "${local.name_prefix}-raw-artifacts-${var.project_id}"
  location      = var.region
  storage_class = "STANDARD"
  force_destroy = var.environment != "prod"

  labels = local.common_labels

  # Uniform bucket-level access (no ACLs, use IAM)
  uniform_bucket_level_access = true

  # Lifecycle: delete raw HTML snapshots after 90 days to control storage costs
  lifecycle_rule {
    condition {
      age            = 90
      matches_prefix = ["snapshots/"]
    }
    action {
      type = "Delete"
    }
  }

  # Transition attachments to Nearline after 30 days (cheaper storage)
  lifecycle_rule {
    condition {
      age            = 30
      matches_prefix = ["attachments/"]
    }
    action {
      type          = "SetStorageClass"
      storage_class = "NEARLINE"
    }
  }

  # Versioning disabled by default to save storage costs
  versioning {
    enabled = false
  }

  cors {
    origin          = ["*"]
    method          = ["GET", "HEAD"]
    response_header = ["Content-Type"]
    max_age_seconds = 3600
  }
}

# Terraform state bucket (create manually before terraform init)
# This is referenced in versions.tf backend config
output "tfstate_bucket_name" {
  description = "Suggested name for Terraform state bucket (create manually)"
  value       = "${var.project_id}-tfstate"
}
