# Part 27 — Redshift Materialized Views, Concurrency & Workload Engineering

## Goal
Prove warehouse workload behavior with measured runtime evidence rather than assuming every optimization is beneficial.

## Materialized-view candidate
`mart.mv_financial_daily` precomputes repeated daily transaction aggregates. The candidate is selected because it combines repeated use, high base-row scan volume and low result cardinality.

Freshness is explicit. An explicitly queried MV can be stale until refreshed. Automatic Redshift query rewrite should only rely on a fresh MV. Controlled refresh occurs after publication/reconciliation succeeds; auto refresh remains a deployment option rather than an assumed guarantee.

## Refresh behavior
A refresh failure must leave the previous valid materialization intact and must not advance the freshness marker. Local DuckDB runtime proves rollback behavior; Redshift design uses `REFRESH MATERIALIZED VIEW` and metadata checks.

## Workload and concurrency
Queue time and execution time are separate signals. The deterministic workload model compares primary capacity with additional eligible concurrency-scaling capacity and records p95 queue time instead of conflating queueing with execution.

## Expensive-query controls
The policy models Redshift Query Monitoring Rules with both maximum scan rows and maximum execution seconds. Expensive queries are aborted rather than allowed to monopolize warehouse capacity.

## Query-plan and runtime truth
`EXPLAIN` is retained for operator/row-shape comparison, but plan cost is not treated as elapsed time. Actual local runtime records median and p95 for both base aggregation and MV-equivalent access. A slower optimization is preserved as evidence with `SLOWER_RETAIN_RESULT`; it is never rewritten as a success claim.

## Runtime boundary
Part 27 creates no new Redshift namespace, workgroup or persistent AWS resource. The authenticated AWS session is unavailable, so Redshift SQL is validated as design while actual measured behavior is local DuckDB 1.5.5 plus deterministic workload simulation.

## Evidence
Primary evidence is under `evidence/part-27/`: DuckDB runtime, failure lab, policy validation, full regression, repository hygiene, remote CI logs and 3-round closure evidence.
