
variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test, or prod."
  }
}

variable "audit_table_name" {
  type = string
}

variable "lock_table_name" {
  type = string
}

variable "deletion_protection_enabled" {
  type    = bool
  default = true
}
