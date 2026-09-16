variable "environment" {
  type = string
}

variable "kms_key_arn" {
  type = string
}

variable "maximum_retry_attempts" {
  type    = number
  default = 3
}

variable "maximum_event_age_seconds" {
  type    = number
  default = 300
}

variable "tags" {
  type    = map(string)
  default = {}
}
