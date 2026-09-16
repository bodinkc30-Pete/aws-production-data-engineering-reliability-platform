variable "environment" {
  type = string
}

variable "database_name" {
  type    = string
  default = "p09_athena_optimized"
}

variable "table_name" {
  type    = string
  default = "retail_events_projected"
}

variable "data_location" {
  type = string
}

variable "result_output_location" {
  type = string
}

variable "kms_key_arn" {
  type = string
}

variable "projection_date_range" {
  type    = string
  default = "2026-08-01,NOW"
}

variable "regions" {
  type    = list(string)
  default = ["ap-southeast-1", "us-east-1"]
}

variable "bytes_scanned_cutoff_per_query" {
  type    = number
  default = 1073741824
  validation {
    condition     = var.bytes_scanned_cutoff_per_query >= 10485760
    error_message = "Athena workgroup cutoff must be at least 10 MiB."
  }
}

variable "selected_engine_version" {
  type    = string
  default = "AUTO"
}

variable "tags" {
  type    = map(string)
  default = {}
}
