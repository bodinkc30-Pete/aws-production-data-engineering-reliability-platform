# Part 23 — Apache Iceberg Lakehouse on S3 + Glue Catalog

## Goal
Add ACID-style snapshot semantics, time travel, schema/partition evolution, compaction controls, and Glue Data Catalog integration to the Project 09 lakehouse design.

## Truth boundary
- Behavior proof is local-compatible deterministic simulation.
- Terraform proves the AWS Glue/S3 Iceberg infrastructure design is syntactically valid.
- No authenticated AWS Iceberg table was created in Part 23 because the configured AWS session is expired and persistent resource cost was not approved.
- Do not claim authenticated AWS Iceberg runtime from this Part.

## Table design
- Apache Iceberg format version 2.
- Parquet data files.
- Glue Data Catalog database and Iceberg catalog table.
- S3 warehouse path is environment-scoped under `lakehouse/<env>/orders_iceberg/`.
- Initial partition spec: day transform on `event_ts`.
- Planned evolved spec: day(`event_ts`) plus bucket(16, `tenant_id`).
- Optimistic concurrency requires the writer's base snapshot to equal the current table head.

## Evolution controls
Schema evolution is intentionally stricter than permissive engine defaults:
- additive nullable fields are accepted;
- removed existing fields are rejected;
- incompatible type changes are rejected;
- newly added required fields are rejected.

Partition evolution creates a new partition-spec ID. Existing snapshots retain their original spec ID and remain time-travel readable.

## Snapshot and rollback model
Every create, append, schema evolution, partition evolution, compaction, or rollback operation creates an immutable snapshot record.
Rollback does not delete later history. It creates a new snapshot whose rows/files/schema/spec match the selected prior snapshot.

## Compaction strategy
- Strategy: binpack.
- Production target file size: 512 MiB.
- Managed optimizer minimum input files: 100 by default.
- The deterministic failure lab uses a smaller bounded target only to prove behavior quickly.
- A compaction is valid only when query reconciliation before/after is exact.

## Failure evidence
The Part 23 failure lab proves:
- a stale writer is rejected by the base-snapshot guard;
- a breaking schema change is rejected;
- six small files are compacted into fewer files;
- compaction preserves the exact query result set;
- time travel remains available to prior snapshots;
- rollback creates a new snapshot and restores the exact prior query state.

## AWS infrastructure design
Terraform declares:
- Glue Catalog database;
- Glue Catalog Iceberg v2 table with explicit schema and partition transform;
- environment-scoped S3 table location;
- binpack Glue table optimizer;
- snapshot-retention optimizer with expired-file cleanup;
- optimizers are opt-in and require an explicit optimizer role ARN.

## Safe portfolio claim
Designed and validated an Apache Iceberg lakehouse control plane with snapshot/time-travel semantics, optimistic write conflict handling, schema and partition evolution, small-file compaction, rollback proof, Glue Catalog IaC, deterministic failure tests, and CI policy gates. Authenticated AWS Iceberg runtime is not claimed.
