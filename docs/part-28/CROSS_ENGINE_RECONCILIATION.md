# Part 28 — Cross-Engine Reconciliation: S3 / Athena / Redshift

## Goal
Prove that storage, query, and warehouse representations preserve the same business truth before publication.

## Runtime proof
- S3 representation: partitioned Parquet read directly with PyArrow.
- Athena-equivalent path: DuckDB external Parquet query.
- Redshift-equivalent path: DuckDB physical warehouse table loaded from the same Parquet facts.
- AWS runtime is not claimed for this Part because the AWS session is expired and no new persistent cost was approved.

## Reconciliation dimensions
1. Row count.
2. Distinct business-key set.
3. Aggregate monetary amount after currency-scale normalization.
4. Canonical SHA-256 per business row.
5. Partition inventory.
6. Semantic-state counts and row-level semantic-state equality.
7. Duplicate-key detection.
8. Discrepancy drill-down to partition/key/field cause.

## Canonical truth
The canonical field order is business key, partition date, normalized amount, semantic state, status, and synthetic marker.
Amount normalization uses currency scale `0.01` with half-up rounding before hashing.

## Truth-preservation rules
- `MISSING` is not zero.
- `ZERO` is an observed numeric zero.
- `UNKNOWN`, `NOT_APPLICABLE`, `NOT_COLLECTED`, `SOURCE_DELAYED`, `INVALID`, `REDACTED`, `ESTIMATED`, and `SYNTHETIC` remain distinct states.
- Technical query success cannot override a reconciliation failure.
- Duplicate warehouse rows are blocking defects even when aggregate totals happen to match.
- Missing or extra partitions are blocking defects.

## Failure and recovery proof
The deterministic failure lab injects:
- a missing partition,
- a duplicate warehouse row,
- an amount mismatch,
- a `NULL` / `MISSING` to `0` / `ZERO` semantic mismatch.

The failed run records row/key/hash/amount/semantic discrepancies. Recovery restores the canonical facts and reruns reconciliation; publication can reopen only when the drill-down is empty and every comparison passes.

## AWS-compatible SQL boundary
`sql/part-28/athena_reconciliation.sql` defines Athena-side summary/hash evidence over catalog data in S3.
`sql/part-28/redshift_reconciliation.sql` defines Redshift-side summary/hash evidence using `SHA2(...,256)`.
The Python canonicalizer remains the cross-engine reference contract so engine-specific formatting cannot silently redefine business truth.
