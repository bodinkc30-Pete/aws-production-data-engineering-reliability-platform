variable "environment" {
  type        = string
  description = "Deployment environment."
  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test, or prod."
  }
}

variable "account_root_arn" {
  type        = string
  description = "Account root ARN supplied only at deploy time."
}

variable "key_admin_role_arn" {
  type        = string
  description = "Dedicated KMS administration role ARN."
}

variable "app_runtime_role_arn" {
  type        = string
  description = "Application runtime role ARN allowed to retrieve the environment secret."
}

variable "app_runtime_role_name" {
  type        = string
  description = "Application runtime role name for inline least-privilege retrieval policy."
}

variable "kms_rotation_period_days" {
  type        = number
  default     = 90
  description = "Automatic KMS key rotation period."
}

variable "secret_rotation_days" {
  type        = number
  default     = 30
  description = "Secrets Manager rotation interval when a rotation function is supplied."
}

variable "rotation_lambda_arn" {
  type        = string
  default     = null
  nullable    = true
  description = "Optional rotation Lambda ARN; null keeps deployment mutation disabled."
}
