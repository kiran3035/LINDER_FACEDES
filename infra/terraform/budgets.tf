# =============================================================================
# Budget Alerts - Early warning if costs exceed threshold
# =============================================================================

resource "google_billing_budget" "main" {
  billing_account = data.google_project.project.billing_account_id

  display_name = "${local.name_prefix} Monthly Budget"

  budget_filter {
    projects = ["projects/${data.google_project.project.number}"]
    services = []  # All services
  }

  amount {
    specified_amount {
      currency_code = "USD"
      units         = tostring(var.monthly_budget_usd)
    }
  }

  threshold_rules {
    threshold_percent = 0.5  # Alert at 50%
  }

  threshold_rules {
    threshold_percent = 0.9  # Alert at 90%
  }

  threshold_rules {
    threshold_percent = 1.0  # Alert at 100%
    spend_basis       = "FORECASTED_SPEND"
  }

  all_updates_rule {
    monitoring_notification_channels = []
    pubsub_topic                     = google_pubsub_topic.alert_events.id
    schema_version                   = "1.0"
    disable_default_iam_recipients   = false
  }

  depends_on = [google_project_service.apis]
}
