# =============================================================================
# Secret Manager - All runtime secrets
# Free tier: 6 active secret versions, 10K access operations/month
# =============================================================================

locals {
  secrets = {
    jwt_secret_key     = "JWT signing key for API authentication"
    smtp_password      = "SMTP server password for alert emails"
    admin_password     = "Initial admin account password (bcrypt hash)"
    api_key_internal   = "Internal API key for worker-to-API communication"
  }
}

resource "google_secret_manager_secret" "secrets" {
  for_each  = local.secrets
  secret_id = "${local.name_prefix}-${replace(each.key, "_", "-")}"
  labels    = local.common_labels

  replication {
    auto {}
  }

  depends_on = [google_project_service.apis]
}

# Output secret resource names so CI/CD can populate them
output "secret_names" {
  description = "Secret Manager secret resource names to populate via create_secret.sh"
  value = {
    for k, v in google_secret_manager_secret.secrets : k => v.name
  }
}
