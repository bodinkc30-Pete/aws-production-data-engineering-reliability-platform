output "required_cost_allocation_tags" {
  value       = local.required_cost_allocation_tags
  description = "Mandatory attribution tags expected on workload resources."
}

output "budget_name" {
  value = aws_budgets_budget.monthly.name
}

output "anomaly_monitor_arn" {
  value = aws_ce_anomaly_monitor.service.arn
}