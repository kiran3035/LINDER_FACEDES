# =============================================================================
# Pub/Sub - Job fan-out and decoupling
# Free tier: 10 GB/month of message throughput
# =============================================================================

# Topic: crawl work items (scheduler publishes source IDs here)
resource "google_pubsub_topic" "crawl_requests" {
  name   = "${local.name_prefix}-crawl-requests"
  labels = local.common_labels

  message_retention_duration = "86400s" # 1 day

  depends_on = [google_project_service.apis]
}

# Dead-letter topic for failed crawl jobs
resource "google_pubsub_topic" "crawl_dead_letter" {
  name   = "${local.name_prefix}-crawl-dead-letter"
  labels = local.common_labels

  message_retention_duration = "604800s" # 7 days
}

# Subscription for worker to pull crawl jobs
resource "google_pubsub_subscription" "crawl_worker" {
  name   = "${local.name_prefix}-crawl-worker"
  topic  = google_pubsub_topic.crawl_requests.name
  labels = local.common_labels

  ack_deadline_seconds       = 300 # 5 min; crawls can be slow
  message_retention_duration = "86400s"

  retry_policy {
    minimum_backoff = "30s"
    maximum_backoff = "600s"
  }

  dead_letter_policy {
    dead_letter_topic     = google_pubsub_topic.crawl_dead_letter.id
    max_delivery_attempts = 3
  }

  expiration_policy {
    ttl = "" # Never expire
  }
}

# Topic: enrichment pipeline (crawl job publishes raw doc IDs here)
resource "google_pubsub_topic" "enrich_requests" {
  name   = "${local.name_prefix}-enrich-requests"
  labels = local.common_labels

  message_retention_duration = "86400s"
}

resource "google_pubsub_subscription" "enrich_worker" {
  name   = "${local.name_prefix}-enrich-worker"
  topic  = google_pubsub_topic.enrich_requests.name
  labels = local.common_labels

  ack_deadline_seconds       = 300
  message_retention_duration = "86400s"

  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "300s"
  }
}

# Topic: score requests (enrich job publishes opportunity IDs here)
resource "google_pubsub_topic" "score_requests" {
  name   = "${local.name_prefix}-score-requests"
  labels = local.common_labels

  message_retention_duration = "86400s"
}

resource "google_pubsub_subscription" "score_worker" {
  name   = "${local.name_prefix}-score-worker"
  topic  = google_pubsub_topic.score_requests.name
  labels = local.common_labels

  ack_deadline_seconds       = 120
  message_retention_duration = "86400s"

  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "120s"
  }
}

# Topic: alert events
resource "google_pubsub_topic" "alert_events" {
  name   = "${local.name_prefix}-alert-events"
  labels = local.common_labels

  message_retention_duration = "86400s"
}

resource "google_pubsub_subscription" "alert_worker" {
  name   = "${local.name_prefix}-alert-worker"
  topic  = google_pubsub_topic.alert_events.name
  labels = local.common_labels

  ack_deadline_seconds       = 60
  message_retention_duration = "86400s"
}

# IAM: allow dead-letter publisher role for Pub/Sub service agent
data "google_project" "project" {
  project_id = var.project_id
}

resource "google_pubsub_topic_iam_member" "dead_letter_publisher" {
  topic  = google_pubsub_topic.crawl_dead_letter.name
  role   = "roles/pubsub.publisher"
  member = "serviceAccount:service-${data.google_project.project.number}@gcp-sa-pubsub.iam.gserviceaccount.com"
}

resource "google_pubsub_subscription_iam_member" "dead_letter_subscriber" {
  subscription = google_pubsub_subscription.crawl_worker.name
  role         = "roles/pubsub.subscriber"
  member       = "serviceAccount:service-${data.google_project.project.number}@gcp-sa-pubsub.iam.gserviceaccount.com"
}
