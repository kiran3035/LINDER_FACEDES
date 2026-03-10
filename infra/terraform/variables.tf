variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region for all resources"
  type        = string
  default     = "us-central1"
}

variable "environment" {
  description = "Deployment environment (dev, staging, prod)"
  type        = string
  default     = "prod"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be dev, staging, or prod."
  }
}

variable "app_name" {
  description = "Application name prefix"
  type        = string
  default     = "lindner-bid"
}

variable "alert_email" {
  description = "Email address for budget alerts and notifications"
  type        = string
}

variable "monthly_budget_usd" {
  description = "Monthly budget limit in USD for billing alerts"
  type        = number
  default     = 10
}

variable "api_image" {
  description = "Docker image for the API service (full Artifact Registry path)"
  type        = string
  default     = ""
}

variable "worker_image" {
  description = "Docker image for the worker jobs (full Artifact Registry path)"
  type        = string
  default     = ""
}

variable "web_image" {
  description = "Docker image for the web frontend (full Artifact Registry path)"
  type        = string
  default     = ""
}

variable "crawl_schedule" {
  description = "Cron schedule for crawl job (default: every 6 hours)"
  type        = string
  default     = "0 */6 * * *"
}

variable "digest_schedule" {
  description = "Cron schedule for daily digest email"
  type        = string
  default     = "0 7 * * *"
}

variable "enable_ai_enrichment" {
  description = "Feature flag to enable LLM/embedding enrichment (incurs cost)"
  type        = bool
  default     = false
}

variable "enable_ocr" {
  description = "Feature flag to enable OCR processing (incurs cost)"
  type        = bool
  default     = false
}

variable "max_crawl_pages_per_source" {
  description = "Maximum pages to crawl per source per run"
  type        = number
  default     = 50
}

variable "max_attachment_downloads_per_run" {
  description = "Maximum attachment downloads per crawl run"
  type        = number
  default     = 20
}

variable "max_attachment_size_mb" {
  description = "Maximum attachment size to download in MB"
  type        = number
  default     = 25
}
