# =============================================================================
# Cloud Run Services and Jobs
# Free tier: 2M requests/mo, 360K vCPU-sec/mo, 180K GiB-sec/mo per project
# All services: min-instances=0 (scale to zero when idle)
# =============================================================================

locals {
  # Common environment variables injected into all services
  common_env = [
    {
      name  = "GCP_PROJECT_ID"
      value = var.project_id
    },
    {
      name  = "GCP_REGION"
      value = var.region
    },
    {
      name  = "ENVIRONMENT"
      value = var.environment
    },
    {
      name  = "ENABLE_AI_ENRICHMENT"
      value = tostring(var.enable_ai_enrichment)
    },
    {
      name  = "ENABLE_OCR"
      value = tostring(var.enable_ocr)
    },
    {
      name  = "STORAGE_BUCKET"
      value = google_storage_bucket.raw_artifacts.name
    },
    {
      name  = "CRAWL_REQUESTS_TOPIC"
      value = google_pubsub_topic.crawl_requests.name
    },
    {
      name  = "ENRICH_REQUESTS_TOPIC"
      value = google_pubsub_topic.enrich_requests.name
    },
    {
      name  = "SCORE_REQUESTS_TOPIC"
      value = google_pubsub_topic.score_requests.name
    },
    {
      name  = "ALERT_EVENTS_TOPIC"
      value = google_pubsub_topic.alert_events.name
    },
    {
      name  = "MAX_CRAWL_PAGES_PER_SOURCE"
      value = tostring(var.max_crawl_pages_per_source)
    },
    {
      name  = "MAX_ATTACHMENT_DOWNLOADS_PER_RUN"
      value = tostring(var.max_attachment_downloads_per_run)
    },
    {
      name  = "MAX_ATTACHMENT_SIZE_MB"
      value = tostring(var.max_attachment_size_mb)
    },
  ]

  # Secret refs
  secret_env = [
    {
      name       = "JWT_SECRET_KEY"
      secret_id  = "${local.name_prefix}-jwt-secret-key"
      version_id = "latest"
    },
    {
      name       = "SMTP_PASSWORD"
      secret_id  = "${local.name_prefix}-smtp-password"
      version_id = "latest"
    },
  ]
}

# --- API Service ---
resource "google_cloud_run_v2_service" "api" {
  name     = "${local.name_prefix}-api"
  location = var.region
  labels   = local.common_labels

  ingress = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.api.email

    scaling {
      min_instance_count = 0
      max_instance_count = 3
    }

    containers {
      image = var.api_image != "" ? var.api_image : "us-docker.pkg.dev/cloudrun/container/hello"

      ports {
        container_port = 8000
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
        cpu_idle          = true
        startup_cpu_boost = true
      }

      dynamic "env" {
        for_each = local.common_env
        content {
          name  = env.value.name
          value = env.value.value
        }
      }

      dynamic "env" {
        for_each = local.secret_env
        content {
          name = env.value.name
          value_source {
            secret_key_ref {
              secret  = env.value.secret_id
              version = env.value.version_id
            }
          }
        }
      }

      startup_probe {
        http_get {
          path = "/health"
          port = 8000
        }
        initial_delay_seconds = 5
        period_seconds        = 5
        failure_threshold     = 10
      }

      liveness_probe {
        http_get {
          path = "/health"
          port = 8000
        }
        period_seconds    = 30
        failure_threshold = 3
      }
    }
  }

  depends_on = [
    google_project_service.apis,
    google_project_iam_member.api_firestore,
    google_project_iam_member.api_secrets,
  ]
}

# --- Web Frontend Service ---
resource "google_cloud_run_v2_service" "web" {
  name     = "${local.name_prefix}-web"
  location = var.region
  labels   = local.common_labels

  ingress = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.web.email

    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    containers {
      image = var.web_image != "" ? var.web_image : "us-docker.pkg.dev/cloudrun/container/hello"

      ports {
        container_port = 3000
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
        cpu_idle          = true
        startup_cpu_boost = true
      }

      env {
        name  = "NEXT_PUBLIC_API_URL"
        value = google_cloud_run_v2_service.api.uri
      }

      env {
        name  = "NODE_ENV"
        value = "production"
      }
    }
  }

  depends_on = [
    google_project_service.apis,
    google_cloud_run_v2_service.api,
  ]
}

# --- Worker: Crawl Job ---
resource "google_cloud_run_v2_job" "crawl" {
  name     = "${local.name_prefix}-crawl"
  location = var.region
  labels   = local.common_labels

  template {
    template {
      service_account = google_service_account.worker.email

      max_retries = 2

      timeout = "1800s" # 30 min max per crawl run

      containers {
        image   = var.worker_image != "" ? var.worker_image : "us-docker.pkg.dev/cloudrun/container/hello"
        command = ["python", "-m", "jobs.entrypoint"]
        args    = ["--job", "crawl"]

        resources {
          limits = {
            cpu    = "1"
            memory = "1Gi"
          }
        }

        dynamic "env" {
          for_each = local.common_env
          content {
            name  = env.value.name
            value = env.value.value
          }
        }

        dynamic "env" {
          for_each = local.secret_env
          content {
            name = env.value.name
            value_source {
              secret_key_ref {
                secret  = env.value.secret_id
                version = env.value.version_id
              }
            }
          }
        }
      }
    }
  }

  depends_on = [google_project_service.apis]
}

# --- Worker: Enrich Job ---
resource "google_cloud_run_v2_job" "enrich" {
  name     = "${local.name_prefix}-enrich"
  location = var.region
  labels   = local.common_labels

  template {
    template {
      service_account = google_service_account.worker.email
      max_retries     = 2
      timeout         = "900s"

      containers {
        image   = var.worker_image != "" ? var.worker_image : "us-docker.pkg.dev/cloudrun/container/hello"
        command = ["python", "-m", "jobs.entrypoint"]
        args    = ["--job", "enrich"]

        resources {
          limits = {
            cpu    = "1"
            memory = "1Gi"
          }
        }

        dynamic "env" {
          for_each = local.common_env
          content {
            name  = env.value.name
            value = env.value.value
          }
        }
      }
    }
  }
}

# --- Worker: Score Job ---
resource "google_cloud_run_v2_job" "score" {
  name     = "${local.name_prefix}-score"
  location = var.region
  labels   = local.common_labels

  template {
    template {
      service_account = google_service_account.worker.email
      max_retries     = 3
      timeout         = "600s"

      containers {
        image   = var.worker_image != "" ? var.worker_image : "us-docker.pkg.dev/cloudrun/container/hello"
        command = ["python", "-m", "jobs.entrypoint"]
        args    = ["--job", "score"]

        resources {
          limits = {
            cpu    = "1"
            memory = "512Mi"
          }
        }

        dynamic "env" {
          for_each = local.common_env
          content {
            name  = env.value.name
            value = env.value.value
          }
        }
      }
    }
  }
}

# --- Worker: Digest Job ---
resource "google_cloud_run_v2_job" "digest" {
  name     = "${local.name_prefix}-digest"
  location = var.region
  labels   = local.common_labels

  template {
    template {
      service_account = google_service_account.worker.email
      max_retries     = 1
      timeout         = "300s"

      containers {
        image   = var.worker_image != "" ? var.worker_image : "us-docker.pkg.dev/cloudrun/container/hello"
        command = ["python", "-m", "jobs.entrypoint"]
        args    = ["--job", "digest"]

        resources {
          limits = {
            cpu    = "500m"
            memory = "256Mi"
          }
        }

        dynamic "env" {
          for_each = local.common_env
          content {
            name  = env.value.name
            value = env.value.value
          }
        }

        dynamic "env" {
          for_each = local.secret_env
          content {
            name = env.value.name
            value_source {
              secret_key_ref {
                secret  = env.value.secret_id
                version = env.value.version_id
              }
            }
          }
        }
      }
    }
  }
}
