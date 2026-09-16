# Part 7 — Pipeline Reliability & Failure Lab

## Objective

Intentionally break representative pipeline conditions and prove that failure is detected, contained, recorded, and never silently published.

Part 7 follows the engineering loop:

`BREAK → DETECT → RECORD → CONTAIN → VERIFY EXPECTED BEHAVIOR`

Recovery, RCA, alerting, post-recovery reconciliation, and prevention controls are expanded in Part 8.

## Truth Preservation signature incident

The signature case is intentionally counter-intuitive:

`technical execution = SUCCEEDED`

`required business field = missing`

`DQ status = FAIL`

`Gold publication = BLOCKED`

## Incident classes

The lab covers all 17 Master Handoff incident classes:

1. Missing S3 file
2. Empty / corrupt CSV
3. Missing column
4. Schema / datatype drift
5. Duplicate payment
6. Duplicate event
7. Late event
8. API timeout / 5xx
9. Database unavailable
10. IAM AccessDenied
11. Glue job failure
12. Spark skew / OOM where feasible
13. Redshift load / query failure
14. Partial load
15. Slow query
16. Reconciliation mismatch
17. Silent data failure

Every incident has a machine-readable record under `evidence/part-07/incidents/` with expected behavior, actual behavior, detection signal, technical/data/publication status, and evidence mode.

## Evidence modes

`LOCAL_REAL_DATA_FIXTURE` means a real local bad-data fixture from the committed dataset was evaluated.

`LOCAL_REAL_FILE_CHECK` / `LOCAL_REAL_PARSER` means the filesystem or parser actually experienced the injected local failure.

`LOCAL_DETERMINISTIC_RECONCILIATION` / `LOCAL_DETERMINISTIC_PERFORMANCE_SIGNAL` means a controlled deterministic signal was used to prove detection logic.

`DETERMINISTIC_SERVICE_SIMULATION` remains the behavior-test mode for API, DB, IAM, Glue, Spark, and Redshift service failures. Authenticated AWS control-plane corroboration was additionally captured for S3 missing object, Glue missing job, and Redshift Data API failure. Simulation-only cases remain explicitly labeled and are never presented as real cloud runtime failures.

## Missing-data corruption coverage

The lab reuses all 15 Part 1 bad-data fixtures, including required NULL, empty/whitespace, zero↔NULL corruption, conditional required fields, missing column, parse-to-NULL drift, missing reference, late data, replay duplicate, equal-row-count missingness mismatch, missing-rate spike, and estimated-as-actual.

The optional-NULL fixture remains a valid PASS case to prevent false-positive DQ behavior.

## Current acceptance state

Local deterministic acceptance and selected authenticated AWS control-plane failure proof are complete. Part 7 is closed after three-round acceptance.
