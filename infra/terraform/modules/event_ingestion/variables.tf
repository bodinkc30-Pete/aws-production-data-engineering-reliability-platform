variable "environment" {
  type        = string
  description = "Environment namespace for event-ingestion resources."

  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test, or prod."
  }
}

variable "bucket_name" {
  type        = string
  description = "Existing data-lake bucket name."
}

variable "bucket_arn" {
  type        = string
  description = "Existing data-lake bucket ARN."
}

variable "queue_kms_key_arn" {
  type        = string
  description = "Customer-managed KMS key ARN required for EventBridge-compatible encrypted SQS queues."
}

variable "raw_prefix" {
  type        = string
  default     = "raw/"
  description = "Only object-created events under this key prefix are accepted."
}

variable "max_receive_count" {
  type        = number
  default     = 5
  description = "Consumer deliveries allowed before SQS moves a message to the processing DLQ."

  validation {
    condition     = var.max_receive_count >= 2 && var.max_receive_count <= 20
    error_message = "max_receive_count must be between 2 and 20."
  }
}

variable "visibility_timeout_seconds" {
  type        = number
  default     = 120
  description = "Main processing queue visibility timeout."
}

variable "event_max_age_seconds" {
  type        = number
  default     = 3600
  description = "Maximum age EventBridge retains an undelivered target event."
}

variable "event_retry_attempts" {
  type        = number
  default     = 8
  description = "Bounded EventBridge delivery retries before its DLQ."
}

variable "main_retention_seconds" {
  type        = number
  default     = 345600
  description = "Four-day main queue retention."
}

variable "dlq_retention_seconds" {
  type        = number
  default     = 1209600
  description = "Fourteen-day DLQ retention for investigation and redrive."
}
