# Interview Talking Points v2

## 60-second summary
Project 09 is an AWS-first data engineering and reliability platform built as an evidence-driven portfolio project. I started with ingestion, Glue/Spark, Redshift, testing and truth preservation, then extended it with event ingestion, CDC, schema evolution, replay, lakehouse patterns, dbt, SCD2, Airflow-compatible orchestration, observability, lineage, security, DR and FinOps controls.

## Strong examples
- **Reliability:** a successful technical job is not accepted as successful data; reconciliation and publication gates remain separate.
- **CDC and replay:** changes are modeled with deduplication, ordering, schema compatibility, backfill and poison-event handling.
- **Warehouse:** SCD2/MERGE and cross-engine reconciliation are tested independently from infrastructure success.
- **Observability:** SLIs/SLOs, incident routing and lineage/impact evidence turn failures into diagnosable operational states.
- **Security:** OIDC/IAM boundaries, governance and secret lifecycle designs follow least-privilege and no-secret-in-Git rules.
- **DR:** restore is accepted only after data, checksum and metadata reconciliation; RPO/RTO assumptions are explicit.
- **FinOps:** resources require attribution, thresholds and teardown proof rather than treating cost as an afterthought.

## Boundary to state clearly
I would describe this as production-style portfolio engineering. Some earlier AWS stages have authenticated AWS evidence; many Extended Phase 2 controls are deterministic local/CI-compatible designs. I would not present those as real enterprise production operation.
