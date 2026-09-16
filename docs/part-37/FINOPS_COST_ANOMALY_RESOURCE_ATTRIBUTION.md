# Part 37 — FinOps, Cost Anomaly & Resource Attribution

## Goal
Part 37 makes cost a tested engineering constraint. It verifies attribution, guardrails, anomaly behavior, runtime limits, and teardown behavior without presenting synthetic estimates as AWS billing truth.

## Required cost-allocation tags
Every modeled workload resource must provide: `Project`, `Environment`, `Owner`, `CostCenter`, `Workload`, `ManagedBy`, and `TTL`.

A missing or empty mandatory tag produces `UNTAGGED_RESOURCE`. Cost attribution is blocked instead of assigning the resource to an unknown bucket.

## Cost ownership
`Owner` identifies the accountable engineering owner, `CostCenter` identifies the portfolio/accounting boundary, and `Workload` is the allocation dimension used by the deterministic proof. The policy keeps ownership separate from raw resource identifiers.

## Budget and usage limits
The portfolio design budget is USD 10 per month for test logic only. Warning is modeled at 80 percent and the hard threshold at 100 percent. Reaching or exceeding the hard threshold produces `BUDGET_THRESHOLD_BREACH`.

Additional engineering limits are modeled for Athena scan size, Redshift Serverless runtime, and ephemeral resource TTL. These are portfolio guardrails, not claims about AWS service quotas.

## Cost anomaly model
A local deterministic anomaly is raised only when both an absolute and percentage change threshold are met. A new non-zero cost from a zero baseline is also treated as an anomaly when the absolute threshold is met.

Terraform models an AWS Cost Explorer service anomaly monitor and subscription, but Part 37 does not claim an authenticated Cost Explorer anomaly event was created or observed.

## Per-workload cost notes
The policy documents cost drivers and controls for ingestion, streaming, lakehouse, warehouse, orchestration, and observability workloads. The notes are engineering guidance and are deliberately separated from billing evidence.

## Unexpected always-on resources
Ephemeral workloads have explicit expected runtime limits. A resource that exceeds its expected runtime while `always_on_allowed=false` produces `UNEXPECTED_ALWAYS_ON_RESOURCE`.

This rule is especially important for warehouse/serverless compute, streaming resources, schedulers, and temporary proof infrastructure that could otherwise keep accruing cost.

## Teardown enforcement
Part closure requires teardown verification. If any expected ephemeral resource remains, the result is `TEARDOWN_FAILURE` and closure must be blocked.

The local proof uses sanitized synthetic resource IDs only. No live resource is created for Part 37.

## Failure signatures
The failure lab proves detection of:
- missing mandatory cost-allocation tag → `UNTAGGED_RESOURCE`
- unexpected runtime beyond the allowed window → `UNEXPECTED_ALWAYS_ON_RESOURCE`
- budget hard-threshold breach → `BUDGET_THRESHOLD_BREACH`
- remaining resource after teardown → `TEARDOWN_FAILURE`
- abnormal cost jump → `COST_ANOMALY_DETECTED`

## Terraform design
`infra/terraform/modules/finops_cost_control` models:
- mandatory attribution tag values as a single local map
- `aws_budgets_budget` monthly cost guardrail
- `aws_ce_anomaly_monitor` service-level anomaly monitoring
- `aws_ce_anomaly_subscription` threshold notification design

Deployment requires an approved email destination. The module is validated without applying or creating resources.

## CI gate
The `finops-cost-control-policy` job runs Part 37 tests, sanitized cost proof, failure lab, Terraform fmt/init/validate, and policy validation on GitHub Actions.

## Evidence and truth boundary
`evidence/part-37/cost_control_proof.json` contains sanitized synthetic estimates for deterministic testing. The numbers must not be described as actual AWS charges, invoices, remaining credits, refunds, or verified billing data.

Part 37 claims local deterministic FinOps behavior plus validated Terraform design and CI evidence. Unless separate authenticated runtime evidence is explicitly created, it does not claim live AWS Budgets or Cost Explorer enforcement.

## Portfolio / interview mapping
This Part demonstrates that a Data Engineer can connect workload architecture to ownership and cost controls, reject unattributed resources, model budget/anomaly guardrails, and make teardown a release condition rather than an informal cleanup step.