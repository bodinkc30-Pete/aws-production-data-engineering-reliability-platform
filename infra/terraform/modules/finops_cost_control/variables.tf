variable "project_name" {
  type    = string
  default = "p09"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "owner" {
  type    = string
  default = "data-platform"
}

variable "cost_center" {
  type    = string
  default = "portfolio"
}

variable "workload" {
  type    = string
  default = "platform"
}

variable "managed_by" {
  type    = string
  default = "terraform"
}

variable "ttl" {
  type    = string
  default = "ephemeral"
}

variable "monthly_budget_usd" {
  type    = number
  default = 10
  validation {
    condition     = var.monthly_budget_usd > 0
    error_message = "monthly_budget_usd must be positive."
  }
}

variable "budget_warning_percent" {
  type    = number
  default = 80
}

variable "budget_alert_email" {
  type        = string
  description = "Approved email destination supplied only at deployment time."
}

variable "anomaly_threshold_usd" {
  type    = number
  default = 1
}