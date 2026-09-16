variable "registry_name" {
  type        = string
  description = "Dedicated Glue Schema Registry name."
}

variable "schema_name" {
  type        = string
  description = "Logical contract name."
}

variable "compatibility" {
  type        = string
  default     = "BACKWARD_ALL"
  description = "Glue Schema Registry compatibility mode."

  validation {
    condition = contains([
      "NONE", "DISABLED", "BACKWARD", "BACKWARD_ALL",
      "FORWARD", "FORWARD_ALL", "FULL", "FULL_ALL"
    ], var.compatibility)
    error_message = "compatibility must be a supported Glue Schema Registry mode."
  }
}

variable "schema_definition" {
  type        = string
  description = "Initial JSON schema definition."

  validation {
    condition     = can(jsondecode(var.schema_definition))
    error_message = "schema_definition must be valid JSON."
  }
}

variable "tags" {
  type        = map(string)
  default     = {}
  description = "Tags applied to Glue registry resources."
}
