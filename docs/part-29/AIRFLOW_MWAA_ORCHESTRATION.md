# Part 29 — Airflow / MWAA-Compatible Orchestration Engineering

## Goal
Prove DAG-based dependency, scheduling, retries, pools/concurrency, controlled backfill, parameterization, and AWS operator compatibility without creating an always-on MWAA environment.

## Runtime boundary
- Actual local-compatible runtime: Apache Airflow 3.3.1 on Linux Docker, Python 3.12.
- MWAA compatibility target: Airflow 3.3.1 with Amazon provider 9.34.0.
- Authenticated MWAA runtime: NOT RUN because persistent cloud cost was not approved.
- Native Windows is not used as acceptance runtime because Airflow requires a POSIX-compatible environment; Docker/WSL provides that boundary.

## DAG design
`p09_part29_pipeline` executes:

`validate_params -> source_ready -> ingest -> transform -> data_quality -> reconcile -> publish`

Publication is allowed only when data quality and reconciliation succeed. Technical task success never overrides a deterministic data failure.

## Scheduling and concurrency
- Schedule: `0 2 * * *`.
- `catchup=false` for normal scheduled operation.
- `max_active_runs=1` prevents overlapping normal DAG runs.
- `max_active_tasks=4` bounds DAG task concurrency.
- `p09_data_platform_pool` uses 2 slots for resource-heavy work.

## Retry and failure policy
- Transient technical failures may retry up to the configured boundary.
- Deterministic DQ/reconciliation failures fail immediately and require root-cause correction.
- Upstream failure blocks downstream publication.
- Missed schedules are detected explicitly rather than inferred as zero activity.

## Backfill
Backfill uses an explicit business-date window and maximum active-run boundary of 1. Overlapping backfill windows are rejected before execution. This preserves the Part 21 replay/idempotency controls instead of creating a second uncontrolled replay path.

## AWS operator compatibility
The Linux runtime imports the MWAA-compatible provider classes for:
- S3 readiness sensor
- Glue job execution
- Athena query execution
- Redshift Data API execution

The Part 29 DAG itself uses local-safe task bodies during proof; importing AWS operators proves compatibility without contacting AWS or creating resources.

## Failure evidence
The failure lab proves upstream failure containment, transient retry recovery, deterministic failure without retry, missed-schedule detection, pool capacity behavior, and backfill-overlap rejection.

## Safe portfolio claim
Designed and executed an Apache Airflow 3.3.1 orchestration workflow with dependency controls, bounded retries/concurrency, parameterized scheduling, backfill-overlap protection, DQ/reconciliation publication gating, MWAA-compatible AWS operator imports, deterministic failure tests, and remote CI proof. Authenticated MWAA runtime is not claimed.
