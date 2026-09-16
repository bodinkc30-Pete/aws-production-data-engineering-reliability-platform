variable "bucket_name" {
  type        = string
  description = "Globally unique S3 bucket name supplied at deploy time."

  validation {
    condition     = length(var.bucket_name) >= 3 && length(var.bucket_name) <= 63
    error_message = "bucket_name must be between 3 and 63 characters."
  }
}

variable "retention_days" {
  type        = number
  description = "Current-object retention in days."

  validation {
    condition     = var.retention_days >= 1 && var.retention_days <= 365
    error_message = "retention_days must be between 1 and 365."
  }
}

variable "zones" {
  type        = list(string)
  default     = ["raw", "bronze", "silver", "gold", "rejected", "quarantine"]
  description = "Logical data lake zones."
}
