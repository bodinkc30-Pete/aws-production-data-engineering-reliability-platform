variable "project_name" {
  type        = string
  description = "Project identifier used in recovery resource names."
  default     = "p09"
}

variable "environment" {
  type        = string
  description = "Environment boundary for recovery resources."
  default     = "dev"

  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test, or prod."
  }
}

variable "recovery_bucket_name" {
  type        = string
  description = "Globally unique bucket name used by the recovery design."
  default     = "p09-dev-recovery-design-placeholder"
}

variable "backup_role_arn" {
  type        = string
  description = "IAM role ARN AWS Backup would assume in an authenticated deployment."
  default     = ""
}

variable "protected_resource_arns" {
  type        = list(string)
  description = "Additional critical resource ARNs selected for backup."
  default     = []
}

variable "backup_schedule" {
  type        = string
  description = "AWS Backup cron expression for the recovery design."
  default     = "cron(0 18 * * ? *)"
}

variable "retention_days" {
  type        = number
  description = "Retention period for backup recovery points."
  default     = 35

  validation {
    condition     = var.retention_days >= 7
    error_message = "retention_days must be at least 7."
  }
}

variable "recovery_region" {
  type        = string
  description = "Secondary recovery region documented for manual promotion."
  default     = "ap-southeast-2"
}

variable "kms_key_arn" {
  type        = string
  description = "Existing customer-managed KMS key ARN in the bucket region; this module does not create a key."

  validation {
    condition     = can(regex("^arn:aws:kms:[a-z0-9-]+:[0-9]{12}:key/[A-Za-z0-9-]+$", var.kms_key_arn))
    error_message = "Supply an existing KMS key ARN, not an alias."
  }
}
