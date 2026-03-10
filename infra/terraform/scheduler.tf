# =============================================================================
# Cloud Scheduler - Job triggers
# Free tier: 3 jobs/month free; each additional job $0.10/month
# Strategy: use ONE scheduler job that publishes to Pub/Sub,
# which fans out to per-source crawl jobs (saves scheduler job slots)
# =============================================================================

resource "google_cloud_scheduler_job" "crawl_trigger" {
  name             = "${local.name_prefix}-crawl-trigger"
  description      = "Triggers the crawl job to discover new bid opportunities"
  schedule         = var.crawl_schedule
  time_zone        = "America/Chicago"
  attempt_deadline = "320s"

  # Publish to Pub/Sub topic (fan-out happens in crawl job)
  pubsub_target {
    topic_name = google_pubsub_topic.crawl_requests.id
    data       = base64encode(jsonencode({ "trigger" = "scheduled", "job" = "crawl_all" }))
    attributes = {
      source = "scheduler"
    }
  }

  retry_config {
    retry_count          = 3
    max_retry_duration   = "600s"
    min_backoff_duration = "30s"
    max_backoff_duration = "300s"
  }

  depends_on = [
    google_project_service.apis,
    google_pubsub_topic.crawl_requests,
  ]
}

resource "google_cloud_scheduler_job" "digest_trigger" {
  name             = "${local.name_prefix}-digest-trigger"
  description      = "Triggers daily digest email generation"
  schedule         = var.digest_schedule
  time_zone        = "America/Chicago"
  attempt_deadline = "320s"

  http_target {
    http_method = "POST"
    uri         = "https://${var.region}-run.googleapis.com/apis/run.googleapis.com/v1/namespaces/${var.project_id}/jobs/${google_cloud_run_v2_job.digest.name}:run"

    oauth_token {
      service_account_email = google_service_account.scheduler.email
    }
  }

  retry_config {
    retry_count = 2
  }

  depends_on = [
    google_project_service.apis,
    google_cloud_run_v2_job.digest,
  ]
}
