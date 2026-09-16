# Part 26 — Redshift SCD2, MERGE & Advanced Dimensional Modeling

## Goal
Preserve mutable customer history while supporting current-state warehouse consumption.

## Temporal contract
- Natural key: `customer_id`.
- Surrogate key: stable BIGINT derived from business key + source event.
- Validity is half-open: `[effective_from, effective_to)`.
- Exactly one current row per represented customer has `effective_to IS NULL`.
- Source delete creates a current tombstone; it never erases prior history.
- NULL remains NULL. Missing/unknown attributes are not converted to zero.

## Change handling
- Source `event_id` is the idempotency key.
- Exact duplicate events are ignored.
- Equivalent same-time changes with a new event ID are ignored.
- Same key/time with competing payloads is rejected as ambiguous.
- UPSERT requires a full attribute snapshot.
- Late changes rebuild only the affected customer's ordered timeline.
- Existing version surrogate keys remain stable when a late correction is inserted.

## Redshift design
`sql/part-26/00_scd2_schema_redshift.sql` adds the change ledger, SCD2 history and current projection.
`sql/part-26/01_apply_scd2_redshift.sql` deduplicates staging, MERGEs the ledger, rebuilds affected history and MERGEs the current projection in one transaction.
`sql/part-26/02_validation_and_reconciliation.sql` contains ambiguity, overlap, current-row and source-to-target checks.

## Runtime proof
Part 26 uses DuckDB 1.5.5 as an actual local-compatible SQL engine. The runtime loads SCD2 history, builds the current projection with `MERGE`, deliberately corrupts one current attribute, then reruns MERGE to prove the matched-update path restores the source-of-truth value.

The local runtime proves:
- forward SCD2 changes;
- a late February correction inserted between January and March history;
- stable surrogate keys for pre-existing versions;
- a source delete represented as a tombstone;
- exact duplicate-event idempotency;
- NULL preservation;
- zero validity overlap;
- source-to-target row reconciliation.

## Failure behavior
The deterministic failure lab proves:
- duplicate update is contained without a second history row;
- out-of-order dimension change is inserted into the correct historical interval;
- malformed overlapping validity is detected;
- deleted source entity remains auditable but is excluded from active current rows.

## AWS portability notes
Amazon Redshift `MERGE` supports matched UPDATE/DELETE and not-matched INSERT. The project deduplicates source staging before MERGE and runs the history/current operation transactionally. Stable Redshift surrogate design uses 64-bit `FNV_HASH` over the natural key and event ID.

No Part 26 Redshift compute is created in the current session. Prior Project 09 Redshift runtime evidence remains unchanged; Part 26 adds local-compatible temporal behavior plus Redshift SQL design only.

## Safe portfolio claim
Implemented and tested SCD Type 2 customer history, late-arriving corrections, tombstone deletes, stable surrogate keys, deduplicated MERGE rules and source-to-target reconciliation using an actual DuckDB runtime plus Redshift-compatible SQL design.
