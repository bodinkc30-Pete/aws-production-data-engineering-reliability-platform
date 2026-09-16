variable "environment" {
  type        = string
  description = "Deployment environment bound to the GitHub OIDC subject."

  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test, or prod."
  }
}

variable "oidc_provider_arn" {
  type        = string
  description = "Existing AWS IAM OIDC provider ARN for token.actions.githubusercontent.com."
}

variable "repository_subject_prefix" {
  type        = string
  description = "Immutable GitHub repository subject prefix including owner and repository IDs."
}

variable "project_bucket_name" {
  type        = string
  description = "Environment-specific data lake bucket managed by the deployment role."
}

variable "max_session_duration_seconds" {
  type        = number
  default     = 3600
  description = "Maximum role session duration; intentionally capped at one hour."

  validation {
    condition     = var.max_session_duration_seconds == 3600
    error_message = "Part 16 requires a 3600-second maximum session duration."
  }
}
