output "api_url" {
  description = "Cloud Run API service URL"
  value       = google_cloud_run_v2_service.api.uri
}

output "web_url" {
  description = "Cloud Run web frontend URL"
  value       = google_cloud_run_v2_service.web.uri
}

output "raw_artifacts_bucket" {
  description = "Cloud Storage bucket for raw artifacts"
  value       = google_storage_bucket.raw_artifacts.name
}

output "crawl_requests_topic" {
  description = "Pub/Sub topic for crawl requests"
  value       = google_pubsub_topic.crawl_requests.name
}

output "worker_service_account" {
  description = "Worker service account email"
  value       = google_service_account.worker.email
}

output "api_service_account" {
  description = "API service account email"
  value       = google_service_account.api.email
}

output "artifact_registry_repo" {
  description = "Artifact Registry repository path"
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
}

output "crawl_job_name" {
  description = "Cloud Run Jobs: crawl job name"
  value       = google_cloud_run_v2_job.crawl.name
}

output "enrich_job_name" {
  description = "Cloud Run Jobs: enrich job name"
  value       = google_cloud_run_v2_job.enrich.name
}

output "score_job_name" {
  description = "Cloud Run Jobs: score job name"
  value       = google_cloud_run_v2_job.score.name
}

output "digest_job_name" {
  description = "Cloud Run Jobs: digest job name"
  value       = google_cloud_run_v2_job.digest.name
}
