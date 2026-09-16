# Project 09 — Extended Roadmap / Phase 2
## Enterprise AWS Data Platform Expansion

**Extension status:** PLANNED
**Canonical v1 baseline:** Part 0–11 CLOSED
**Baseline commit:** `d0a573c`
**Extended range:** Part 12–38
**Canonical project identity remains:** Project 09 — AWS Production Data Engineering & Reliability Platform

## Non-negotiable boundary

Phase 2 extends the completed v1 platform. It does not reopen, weaken, renumber, or replace canonical Part 0–11.

Retail / E-commerce / Vending / Payment remains the anchor use case. Synthetic Banking / Financial remains an expansion use case only.

No claim of real bank production ownership, enterprise ownership, or unexecuted AWS services is allowed.

## Execution policy

- Complete one whole Extended Part at a time.
- Every Part must pass Requirements/Structure, Runtime/Data/Tests, and Evidence/Security/Cost gates.
- A technical SUCCESS is never sufficient without data acceptance.
- Observed, missing, zero, unknown, estimated, redacted and synthetic states remain semantically distinct.
- Every meaningful defect creates a test, guardrail, monitor, contract rule or runbook improvement.
- AWS resources must be temporary/bounded unless the user explicitly approves a persistent resource.
- Public portfolio evidence must be sanitized before commit.

## Wave A — Enterprise Delivery Foundation

### Part 12 — Repository Release & GitHub Remote Governance
**Goal:** convert the completed local v1 repository into a controlled remote release workflow.
**Must finish:** remote strategy, public/private decision, repository hygiene, release tag, release notes, issue/PR templates.
**Failure tests:** secret leak prevention, oversized artifact check, broken README links, accidental generated-file commit.
**Evidence:** sanitized remote/release proof only after an explicit repository visibility decision.

### Part 13 — Branch Protection, PR Quality Gates & CODEOWNERS
**Goal:** enforce change review instead of direct uncontrolled production-style changes.
**Must finish:** protected main concept, required CI checks, CODEOWNERS, PR checklist, change-risk classification.
**Failure tests:** failing regression blocks merge; sensitive scan failure blocks merge; malformed IaC blocks merge.
**Evidence:** branch/rule configuration or clearly labeled local policy proof when no remote is configured.

### Part 14 — DEV / TEST / PROD Environment Separation
**Goal:** make configuration promotion explicit and prevent environment mixing.
**Must finish:** environment config model, naming, variable boundaries, synthetic test data policy, promotion matrix.
**Failure tests:** production identifier in DEV, missing environment variable, unsafe cross-environment reference.
**Evidence:** environment matrix, configuration validation, promotion test.

### Part 15 — Terraform Modules, Remote State & Drift Detection
**Goal:** evolve IaC from a single project stack into reusable, reviewable infrastructure modules.
**Must finish:** module boundaries, state strategy, locking design, plan review, drift detection and recovery.
**Failure tests:** drift, invalid module input, state mismatch, destructive-plan detection.
**Evidence:** fmt/validate/plan evidence; remote-state runtime only when cost/security prerequisites are approved.

### Part 16 — OIDC Federation & Environment IAM Boundaries
**Goal:** remove long-lived CI credentials and tighten environment-specific deployment access.
**Must finish:** GitHub OIDC design, environment trust boundaries, least-privilege role model, session limitations.
**Failure tests:** unauthorized environment transition, missing trust condition, excessive action/resource scope.
**Evidence:** policy/trust validation and authenticated proof only after remote repository setup exists.

## Wave B — Advanced Ingestion, Streaming & Change Data

### Part 17 — Event-Driven S3 Ingestion with Queue Buffering
**Goal:** decouple file arrival from processing and make delivery/retry behavior observable.
**Must finish:** S3 event path, EventBridge/SQS pattern, deduplication key, retry/DLQ design, idempotent consumer.
**Failure tests:** duplicate event, out-of-order delivery, poison event, temporary consumer failure.
**Evidence:** event trace, queue metrics, idempotency proof, teardown/cost proof.

### Part 18 — Streaming Reliability v2 with Kinesis
**Goal:** move from basic streaming proof to replayable, failure-aware streaming engineering.
**Must finish:** partition-key strategy, checkpointing, replay window, late events, hot-shard detection, consumer recovery.
**Failure tests:** duplicate event, late event, consumer crash, hot partition, replay after checkpoint loss.
**Evidence:** throughput/lag/replay metrics and bounded stream teardown.

### Part 19 — CDC Engineering with AWS DMS
**Goal:** demonstrate database change capture without pretending batch extracts are CDC.
**Must finish:** source/target contract, inserts/updates/deletes, checkpoint/restart, schema-change handling, reconciliation.
**Failure tests:** connection loss, duplicate change, missed delete, restart from checkpoint, schema evolution.
**Evidence:** short-lived authenticated DMS proof only when cost-approved; otherwise design remains explicitly unexecuted.

### Part 20 — Schema Registry & Contract Evolution
**Goal:** prevent silent producer/consumer breakage as schemas evolve.
**Must finish:** compatibility modes, versioned contracts, additive vs breaking changes, consumer validation, rollback rule.
**Failure tests:** removed required field, incompatible type change, reordered/optional fields, unknown new field.
**Evidence:** compatibility test matrix and CI contract gate.

### Part 21 — Replay, Backfill & Reprocessing Framework
**Goal:** make historical correction and replay a first-class controlled operation.
**Must finish:** replay scope, date/key filters, idempotency, checkpoint override, audit ledger, post-backfill reconciliation.
**Failure tests:** overlapping replay, duplicate output, partial backfill, wrong date range, stale checkpoint.
**Evidence:** controlled replay before/after and exact reconciliation proof.

### Part 22 — Dead-Letter, Poison-Event & Operational Routing
**Goal:** contain bad events without silently losing valid traffic.
**Must finish:** DLQ taxonomy, retry boundary, payload metadata, ownership, alert route, redrive criteria.
**Failure tests:** permanently invalid event, transient error, repeated poison message, DLQ redrive after correction.
**Evidence:** containment/redrive timeline and zero-loss reconciliation.

## Wave C — Lakehouse, Transformation & Warehouse Depth

### Part 23 — Apache Iceberg Lakehouse on S3 + Glue Catalog
**Goal:** add ACID table semantics, snapshots and schema/partition evolution to the lake.
**Must finish:** Iceberg table design, snapshot/time-travel, compaction strategy, partition evolution, catalog integration.
**Failure tests:** conflicting write, bad schema evolution, small-file growth, rollback to prior snapshot.
**Evidence:** snapshot history, before/after compaction, rollback proof and query consistency.

### Part 24 — Athena Optimization & Partition Projection
**Goal:** prove serverless lake querying can be measured and optimized rather than treated as free scanning.
**Must finish:** partition projection, predicate pushdown, column pruning, file-size strategy, bytes-scanned measurement.
**Failure tests:** full-scan query, missing partition, malformed Parquet, stale catalog metadata.
**Evidence:** before/after duration and bytes-scanned evidence with cost-awareness notes.

### Part 25 — dbt Core Transformation, Tests & Documentation
**Goal:** add analytics-engineering style model dependency, tests and documentation without replacing raw DE controls.
**Must finish:** staging/intermediate/mart model layers, sources, generic/singular tests, docs, lineage and CI invocation.
**Failure tests:** uniqueness failure, not-null failure, relationship failure, breaking source schema.
**Evidence:** dbt run/test/docs proof against a supported project engine.

### Part 26 — Redshift SCD2, MERGE & Advanced Dimensional Modeling
**Goal:** handle mutable business entities while preserving historical truth.
**Must finish:** SCD Type 2, MERGE/upsert rules, surrogate keys, effective dates, late corrections, duplicate change handling.
**Failure tests:** duplicate update, out-of-order dimension change, overlapping validity, deleted source entity.
**Evidence:** before/after history rows plus source-to-target reconciliation.

### Part 27 — Redshift Materialized Views, Concurrency & Workload Engineering
**Goal:** extend warehouse proof from table design into repeatable workload behavior.
**Must finish:** materialized view candidates, refresh logic, concurrency behavior, queue/workload concepts, query plan comparison.
**Failure tests:** stale MV, expensive query, concurrency spike, refresh failure.
**Evidence:** measured query/runtime evidence; tuning results retained even when an optimization is slower.

### Part 28 — Cross-Engine Reconciliation: S3 / Athena / Redshift
**Goal:** prove the same business truth across storage/query engines.
**Must finish:** row/key/amount/hash reconciliation, tolerance policy, semantic-state consistency and discrepancy drill-down.
**Failure tests:** missing partition, duplicate warehouse row, amount mismatch, NULL-vs-zero mismatch.
**Evidence:** cross-engine reconciliation matrix and deterministic mismatch recovery.

## Wave D — Orchestration, Observability & DataOps

### Part 29 — Airflow / MWAA-Compatible Orchestration Engineering
**Goal:** add DAG-based dependency, scheduling and backfill skills without requiring always-on MWAA cost.
**Must finish:** DAG design, task dependencies, retries, pools/concurrency, backfill, parameterization, AWS operator compatibility.
**Failure tests:** upstream failure, retryable task, deterministic data failure, missed schedule, backfill overlap.
**Evidence:** local Airflow runtime plus AWS-compatible design; MWAA runtime only when explicitly cost-approved.

### Part 30 — Data Observability SLI / SLO / Error Budgets
**Goal:** turn monitoring metrics into measurable service expectations.
**Must finish:** freshness, completeness, accuracy, volume and pipeline availability SLIs; SLO thresholds; error-budget logic.
**Failure tests:** freshness breach, DQ-rate breach, repeated near-threshold degradation, noisy-alert scenario.
**Evidence:** SLO dashboard/evidence card, breach timeline and action policy.

### Part 31 — Automated Incident Routing & Runbook Automation
**Goal:** reduce manual incident triage while preserving human approval for risky actions.
**Must finish:** EventBridge/SNS-style routing, severity model, ownership, runbook links, safe auto-remediation boundaries.
**Failure tests:** wrong severity, duplicate alert, retry storm, unsafe remediation request.
**Evidence:** alert-to-owner timeline and controlled remediation proof.

### Part 32 — OpenLineage / Metadata Impact Analysis
**Goal:** make upstream/downstream change impact visible across pipelines and models.
**Must finish:** job/dataset lineage events, ownership, field-level impact where feasible, lineage validation and change-impact report.
**Failure tests:** missing lineage edge, renamed field, orphan model, stale lineage metadata.
**Evidence:** lineage graph/export and a real change-impact walkthrough.

### Part 33 — Data Contract CI/CD & Breaking-Change Prevention
**Goal:** make contract compatibility a release gate rather than a documentation-only rule.
**Must finish:** versioned contracts, compatibility checker, producer/consumer ownership, deprecation window and CI gate.
**Failure tests:** required-field removal, incompatible type change, semantic-state collapse, undocumented producer change.
**Evidence:** PR-style contract checks and blocked breaking-change example.

## Wave E — Security, Resilience, FinOps & Enterprise Release

### Part 34 — Lake Formation Fine-Grained Data Governance
**Goal:** move from reviewed governance to enforceable table/column/data-domain boundaries where justified.
**Must finish:** data lake administrator model, LF tags, table/column access, governed sharing and audit evidence.
**Failure tests:** unauthorized column/table access, wrong LF-tag grant, stale grant after schema change.
**Evidence:** positive/negative access proof with all identifiers sanitized.

### Part 35 — KMS & Secret Lifecycle Hardening
**Goal:** deepen encryption and credential lifecycle controls beyond AWS-managed defaults.
**Must finish:** key/secret ownership, rotation concept, usage boundaries, audit trail and application retrieval pattern.
**Failure tests:** denied decrypt/read, rotated secret, wrong environment secret, missing key grant.
**Evidence:** short-lived authenticated proof when safe; no secret values or long-lived credentials stored in the repository.

### Part 36 — Backup, Restore & Disaster-Recovery Engineering
**Goal:** prove recoverability of metadata, configuration and critical data states.
**Must finish:** backup inventory, recovery objectives, restore sequence, metadata/state recovery, regional strategy and verification.
**Failure tests:** deleted object/table, corrupted state, unavailable primary path, incomplete restore.
**Evidence:** timed restore drill, reconciliation after recovery and documented RPO/RTO assumptions.

### Part 37 — FinOps, Cost Anomaly & Resource Attribution
**Goal:** make cost a tested engineering constraint instead of an afterthought.
**Must finish:** tagging, cost ownership, budgets/usage limits, anomaly concepts, per-workload cost notes, teardown enforcement.
**Failure tests:** untagged resource, unexpected always-on resource, threshold breach, teardown failure.
**Evidence:** sanitized cost-control proof; no unsupported credit/billing claims.

### Part 38 — Enterprise Acceptance v2 & Portfolio Release
**Goal:** close Phase 2 with one evidence-backed enterprise-style acceptance package.
**Must finish:** full regression, E2E acceptance, CI/CD, advanced ingestion/CDC/lakehouse/warehouse/observability/security/DR/FinOps proof, final README and JD mapping.
**Failure tests:** repeat signature incidents from earlier waves plus cross-wave regression.
**Evidence:** final portfolio-safe visual package, interview talking points, 3-round acceptance and clean Git release.

## Phase 2 completion rule

Phase 2 is complete only when every Part 12–38 is individually CLOSED and Part 38 passes full cross-wave regression.

A service named in this roadmap is not considered implemented merely because it appears here. Portfolio claims must distinguish `planned`, `simulated`, `local-compatible`, `authenticated AWS runtime`, and `production-style portfolio evidence`.
