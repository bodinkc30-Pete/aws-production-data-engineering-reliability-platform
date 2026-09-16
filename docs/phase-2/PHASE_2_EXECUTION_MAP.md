# Project 09 Phase 2 — Execution Map

## Purpose
Phase 2 adds enterprise depth without invalidating the completed Part 0–11 portfolio release.

## Wave priority

### Wave A — Delivery Foundation (Part 12–16)
Priority: **HIGH**. Strong direct value for enterprise Data Engineer roles.

- Part 12 GitHub remote/release governance — blocked on explicit public/private repository decision before any remote creation.
- Part 13 branch protection / PR gates / CODEOWNERS — high portfolio value after a remote exists.
- Part 14 DEV/TEST/PROD separation — high value, low AWS cost.
- Part 15 Terraform modules/state/drift — high value; remote-state runtime depends on chosen backend strategy.
- Part 16 OIDC/IAM boundaries — high value; requires remote GitHub environment to prove fully.

### Wave B — Advanced Ingestion (Part 17–22)
Priority: **HIGH** for pipeline/reliability roles.

Event-driven ingestion, Kinesis reliability, CDC, schema evolution, replay/backfill and DLQ operations become separate evidence packages rather than one broad streaming Part.

### Wave C — Lakehouse / Warehouse Depth (Part 23–28)
Priority: **HIGH** for modern cloud-data roles.

Iceberg, Athena optimization, dbt, SCD2/MERGE, Redshift workload engineering and cross-engine reconciliation deepen the current S3/Glue/Redshift foundation.

### Wave D — Orchestration / Observability / DataOps (Part 29–33)
Priority: **MEDIUM-HIGH**.

Airflow-compatible orchestration, SLI/SLOs, incident routing, OpenLineage and contract CI/CD target production-operability requirements often missing from basic portfolio pipelines.

### Wave E — Security / Resilience / FinOps / Enterprise Release (Part 34–38)
Priority: **MEDIUM-HIGH**, with several cost/security gates.

Lake Formation enforcement, key/secret lifecycle, DR, FinOps and enterprise acceptance provide the final production-governance layer.

## Cost-gated Parts

- **Part 19 DMS:** run only as a short-lived proof because DMS resources can incur ongoing cost.
- **Part 29 MWAA:** default to local Airflow / MWAA-compatible design; always-on MWAA is not required for portfolio evidence.
- **Part 35 customer-managed KMS / secret lifecycle:** use only when the lifecycle and cleanup implications are understood; do not create keys merely for screenshots.
- **Part 36 DR:** avoid duplicate always-on regional stacks; prefer bounded restore drills.

## Recommended execution order

Default order remains Part 12 → 38. Do not skip ahead merely because a later AWS service is interesting; shared delivery/config/contract controls in earlier Parts become prerequisites for later proof.

## Portfolio claim labels

Every Part must use one of these labels for each major capability:

1. **Authenticated AWS runtime** — actually executed on AWS and evidence captured.
2. **Local-compatible runtime** — executed locally using the same engineering contract/interface.
3. **Deterministic simulation** — deliberately simulated and labeled as such.
4. **Design only / planned** — not executed and never presented as implementation.

The final README should expose only evidence-backed claims, not the entire wish-list of Phase 2 services.
