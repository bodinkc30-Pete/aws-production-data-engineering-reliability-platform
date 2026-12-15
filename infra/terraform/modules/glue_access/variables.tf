variable "environment" {
  type        = string
  description = "Deployment environment name."

  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test, or prod."
  }
}

variable "bucket_arn" {
  type        = string
  description = "Data lake bucket ARN."

  validation {
    condition     = startswith(var.bucket_arn, "arn:aws:s3:::")
    error_message = "bucket_arn must be an S3 bucket ARN."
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

variable "aws_region" {
  type        = string
  description = "Region of the S3 bucket and customer-managed key."
}
