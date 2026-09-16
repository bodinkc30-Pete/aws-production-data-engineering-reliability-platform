variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test, or prod."
  }
}

variable "subnet_ids" {
  type = list(string)
  validation {
    condition     = length(var.subnet_ids) >= 2
    error_message = "At least two subnet IDs are required for the DMS subnet group."
  }
}

variable "vpc_security_group_ids" { type = list(string) }
variable "source_secret_arn" { type = string }
variable "target_secret_arn" { type = string }
variable "secrets_access_role_arn" { type = string }
variable "kms_key_arn" { type = string }
