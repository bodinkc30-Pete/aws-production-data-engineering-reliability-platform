variable "environment" {
  type = string
  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test, or prod."
  }
}

variable "queue_kms_key_arn" {
  type        = string
  description = "Customer-managed KMS key ARN used by SQS and SNS."
}

variable "max_receive_count" {
  type    = number
  default = 5
  validation {
    condition     = var.max_receive_count >= 2 && var.max_receive_count <= 20
    error_message = "max_receive_count must be between 2 and 20."
  }
}

variable "visibility_timeout_seconds" {
  type    = number
  default = 60
}

variable "source_retention_seconds" {
  type    = number
  default = 345600
}

variable "dlq_retention_seconds" {
  type    = number
  default = 1209600
}

variable "dlq_alarm_threshold" {
  type    = number
  default = 1
}

variable "tags" {
  type    = map(string)
  default = {}
}
