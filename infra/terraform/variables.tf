variable "aws_region" {
  type    = string
  default = "ap-southeast-1"
}

variable "environment" {
  type    = string
  default = "dev"

  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test, or prod."
  }
}

variable "project_bucket_name" {
  type        = string
  description = "Globally unique S3 bucket name supplied only at deploy time."

  validation {
    condition     = length(var.project_bucket_name) >= 3 && length(var.project_bucket_name) <= 63
    error_message = "project_bucket_name must be between 3 and 63 characters."
  }
}

variable "retention_days" {
  type        = number
  default     = 14
  description = "Short portfolio retention to reduce storage cost; evidence is stored in Git separately."

  validation {
    condition     = var.retention_days >= 1 && var.retention_days <= 365
    error_message = "retention_days must be between 1 and 365."
  }
}

variable "kms_key_arn" {
  type        = string
  description = "Existing customer-managed KMS key ARN in the bucket region; this module does not create a key."

  validation {
    condition     = can(regex("^arn:aws:kms:[a-z0-9-]+:[0-9]{12}:key/[A-Za-z0-9-]+$", var.kms_key_arn))
    error_message = "Supply an existing KMS key ARN, not an alias."
  }
}
