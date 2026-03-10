# =============================================================================
# Firestore - Native mode (free tier: 1GB, 50K reads/day, 20K writes/day)
# =============================================================================

resource "google_firestore_database" "main" {
  project     = var.project_id
  name        = "(default)"
  location_id = "us-central"
  type        = "FIRESTORE_NATIVE"

  # Point-in-time recovery (optional, free for 7 days)
  point_in_time_recovery_enablement = "POINT_IN_TIME_RECOVERY_DISABLED"

  delete_protection_state = var.environment == "prod" ? "DELETE_PROTECTION_ENABLED" : "DELETE_PROTECTION_DISABLED"

  depends_on = [google_project_service.apis]
}

# Composite indexes for efficient queries
resource "google_firestore_index" "opportunities_by_score" {
  project    = var.project_id
  collection = "opportunities"
  database   = google_firestore_database.main.name

  fields {
    field_path = "status"
    order      = "ASCENDING"
  }
  fields {
    field_path = "match_score"
    order      = "DESCENDING"
  }
  fields {
    field_path = "detected_at"
    order      = "DESCENDING"
  }
}

resource "google_firestore_index" "opportunities_by_source" {
  project    = var.project_id
  collection = "opportunities"
  database   = google_firestore_database.main.name

  fields {
    field_path = "source_id"
    order      = "ASCENDING"
  }
  fields {
    field_path = "detected_at"
    order      = "DESCENDING"
  }
}

resource "google_firestore_index" "crawl_runs_by_source" {
  project    = var.project_id
  collection = "crawl_runs"
  database   = google_firestore_database.main.name

  fields {
    field_path = "source_id"
    order      = "ASCENDING"
  }
  fields {
    field_path = "started_at"
    order      = "DESCENDING"
  }
}
