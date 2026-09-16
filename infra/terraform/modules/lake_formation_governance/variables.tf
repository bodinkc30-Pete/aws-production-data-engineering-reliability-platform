variable "data_lake_admin_arns" {
  type        = set(string)
  description = "Lake Formation administrators. Do not reuse these principals as consumers."
  validation {
    condition     = length(var.data_lake_admin_arns) > 0
    error_message = "At least one data lake administrator ARN is required."
  }
}

variable "retail_analyst_principal" {
  type        = string
  description = "IAM principal for column-scoped retail analytics access."
}

variable "finance_analyst_principal" {
  type        = string
  description = "IAM principal for LF-TBAC finance access."
}

variable "external_account_id" {
  type        = string
  description = "External AWS account receiving the governed share."
  validation {
    condition     = can(regex("^[0-9]{12}$", var.external_account_id))
    error_message = "external_account_id must be a 12-digit AWS account ID."
  }
}

variable "retail_database_name" {
  type    = string
  default = "p09_retail"
}

variable "retail_orders_table_name" {
  type    = string
  default = "orders"
}

variable "finance_database_name" {
  type    = string
  default = "p09_finance"
}

variable "finance_payments_table_name" {
  type    = string
  default = "payments"
}
