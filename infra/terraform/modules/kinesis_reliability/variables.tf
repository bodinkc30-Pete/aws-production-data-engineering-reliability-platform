variable "environment" {
  type        = string
  description = "Deployment environment."
  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test, or prod."
  }
}

variable "stream_name" {
  type        = string
  description = "Kinesis stream name."
}

variable "shard_count" {
  type        = number
  default     = 2
  description = "Provisioned shards for deterministic partition testing."
  validation {
    condition     = var.shard_count >= 2 && var.shard_count <= 10
    error_message = "shard_count must be between 2 and 10 for Part 18."
  }
}

variable "retention_hours" {
  type        = number
  default     = 24
  description = "Replay window retained in Kinesis."
  validation {
    condition     = var.retention_hours >= 24 && var.retention_hours <= 168
    error_message = "retention_hours must be between 24 and 168 for Part 18."
  }
}

variable "kms_key_id" {
  type        = string
  default     = "alias/aws/kinesis"
  description = "KMS key used for stream encryption."
}

variable "checkpoint_table_name" {
  type        = string
  description = "DynamoDB table for per-shard checkpoints."
}

variable "dedup_table_name" {
  type        = string
  description = "DynamoDB table for idempotency keys."
}

variable "shard_level_metrics" {
  type = list(string)
  default = [
    "IncomingBytes",
    "IncomingRecords",
    "WriteProvisionedThroughputExceeded",
    "ReadProvisionedThroughputExceeded",
    "IteratorAgeMilliseconds"
  ]
  description = "Shard-level metrics required for reliability diagnostics."
}
