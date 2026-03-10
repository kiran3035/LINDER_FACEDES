# =============================================================================
# Artifact Registry - Docker image storage
# Free tier: 0.5 GB/month in us-central1
# Note: Keep images small; use multi-stage builds; delete old tags in CI
# =============================================================================

resource "google_artifact_registry_repository" "images" {
  provider = google-beta

  project       = var.project_id
  location      = var.region
  repository_id = "${local.name_prefix}-images"
  description   = "Docker images for Lindner Bid Intelligence Platform"
  format        = "DOCKER"
  labels        = local.common_labels

  # Cleanup policy: keep only 5 most recent versions of each image
  cleanup_policies {
    id     = "keep-minimum-versions"
    action = "KEEP"
    most_recent_versions {
      keep_count = 5
    }
  }

  depends_on = [google_project_service.apis]
}

output "registry_hostname" {
  description = "Artifact Registry hostname for docker push"
  value       = "${var.region}-docker.pkg.dev"
}

output "registry_repository" {
  description = "Full Artifact Registry repository path"
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
}
