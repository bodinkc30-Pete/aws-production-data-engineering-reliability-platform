# Part 24 — Athena Optimization & Partition Projection

## Claim boundary
Part 24 proves Athena optimization semantics with a deterministic local query-cost model, validated Terraform design, and remote GitHub CI. It does not claim a new authenticated Athena query run because the AWS session is expired and persistent-resource cost is not approved.

## Architecture
The projected table is an external Parquet table in Glue Data Catalog with two projected partition columns: `event_date` and `region`. This is intentionally separate from the Iceberg table in Part 23; Iceberg uses hidden partition transforms, while Athena partition projection is modeled here for a conventional projected external table.

Partition projection computes partition values from table properties, avoiding Glue `GetPartitions` lookups during Athena queries. The table uses a custom storage location template based on date and region.

## Query optimization controls
Optimization is decomposed into measurable controls:
- partition filtering reduces candidate files;
- Parquet column pruning reads only selected columns;
- predicate pushdown reduces blocks/pages that need to be read;
- file compaction targets 128 MiB files to reduce file-open overhead;
- the Athena workgroup enforces a 1 GiB bytes-scanned cutoff per query;
- CloudWatch workgroup metrics are enabled in the Terraform design.

## Failure behavior
A full scan is never treated as free. If its measured bytes exceed the workgroup cutoff, the policy result is `BYTES_CUTOFF_BLOCKED`; a narrower full scan is still flagged when no partition predicate is present.

A projected partition that is valid by projection rules but has no S3 data is reported as `MISSING_PARTITION`, not as observed zero. This is stricter than native Athena behavior, which can return zero rows for a projected location that does not exist; the stricter evidence state preserves the project truth rule that Missing does not equal Zero.

Malformed Parquet returns `MALFORMED_PARQUET`. Stale catalog metadata returns `STALE_CATALOG` until the expected version matches the refreshed catalog version.

## File-size strategy
The deterministic dataset begins with 240 files at 32 MiB each across 60 partitions. Compaction rewrites each partition into one 128 MiB file, reducing file count to 60 while preserving the same logical bytes and rows. This improves the duration model through lower file-open overhead; it does not falsely claim that compaction alone lowers bytes scanned.

## Cost-awareness
The evidence stores raw bytes scanned and a scan-cost estimate using the current standard Athena SQL example rate of USD 5/TB. This is an estimate only. Actual Athena billing rounds scanned data and has a minimum per query, and S3/Glue charges are separate.
