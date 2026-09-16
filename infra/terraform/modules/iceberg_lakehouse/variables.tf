variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test, or prod"
  }
}

variable "bucket_name" {
  type = string
}

variable "database_name" {
  type    = string
  default = "p09_lakehouse"
}

variable "table_name" {
  type    = string
  default = "orders_iceberg"
}

variable "optimizer_role_arn" {
  type      = string
  default   = null
  nullable  = true
  sensitive = false
}

variable "target_file_size_bytes" {
  type    = number
  default = 536870912
  validation {
    condition     = var.target_file_size_bytes >= 134217728
    error_message = "target file size must be at least 128 MiB"
  }
}

variable "compaction_min_input_files" {
  type    = number
  default = 100
  validation {
    condition     = var.compaction_min_input_files >= 2
    error_message = "compaction requires at least two input files"
  }
}

variable "snapshot_retention_days" {
  type    = number
  default = 7
}

variable "snapshots_to_retain" {
  type    = number
  default = 10
}
