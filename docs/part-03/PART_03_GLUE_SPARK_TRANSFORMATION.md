# Part 3 — Glue, Spark & Data Transformation

## Scope implemented

Part 3 implements AWS Glue / PySpark transformation from S3 Raw to Bronze and Silver for six representative datasets:

- orders
- transactions
- payments
- vending_sales
- campaign_daily
- shop_daily

Bronze preserves source values plus provenance. Silver applies controlled normalization, type casting, duplicate detection and quarantine without silently converting missing values to zero.

## Truth Preservation design

Bronze retains `__source`, `__source_file`, `__run_id`, `__ingested_at`, and `__processed_at`.

Silver adds raw-value and value-status companions such as `amount__raw` and `amount__value_status`. Numeric casting uses `try_cast`; parse failures become detectable DQ errors instead of silently becoming trusted values.

Quarantined records retain record key, error code/reason, detection timestamp, original payload reference and resolution status.

## Integration fixture

`payments_truth_cases.csv` contains schema-compatible cases for normal rows, legitimate numeric zero, required empty value, whitespace-only value, invalid numeric parse and duplicate business key.

Observed runtime result for payments: 7 input rows → 3 Silver rows + 4 Quarantine rows.
## Data Quality evidence

Glue Data Quality runs against Catalog tables using DQDL rules that explicitly test `NULL`, `EMPTY`, `WHITESPACES_ONLY`, `Completeness`, `IsComplete`, and `IsUnique` where appropriate.

Bronze payments intentionally fails data-quality rules after bad-data injection: score 0.75 with failures for a required missing `payment_id` and whitespace-only `transaction_id`.

Silver payments passes all six DQ rules after quarantine and normalization: score 1.0.

Athena validation proves the trusted Silver output contains 3 rows, exactly 1 legitimate `amount = 0`, and 0 rows where `amount IS NULL`. This is direct evidence for `Missing ≠ Zero`.

## Catalog and schema evidence

Glue Crawlers populate database `p09_de_reliability`. Final Catalog state contains exactly 12 meaningful tables: six Bronze and six Silver.

Crawler sampling was removed after review found `bronze_payments` metadata reported 5 records while runtime DQ measured 7. A full recrawl corrected Bronze to 7 and Silver to 3.

Crawler exclusions prevent `.keep` and `_metrics` paths from becoming portfolio tables. Historical noise tables were deleted and cleanup is now built into the normal orchestration flow.

Bronze `amount` remains string/source representation; Silver `amount` is normalized to double while raw/status companion columns preserve provenance.

## Reliability and error paths

Glue job auto-retry is deliberately disabled (`MaxRetries=0`) so permanent data/schema defects do not automatically consume more DPU. Control-plane calls retry only transient classes such as throttling, service-unavailable, request-timeout and too-many-requests.
## Logging and observability

CloudWatch log groups exist for Glue output/error streams and the successful run is retained as machine-readable evidence. Review found one internal Glue warning: `Logger setup failed for exception analysis`. It was non-fatal: the application run completed `SUCCEEDED`, output datasets were produced, DQ executed, and no Python traceback or PythonException was detected.

## Cost controls

The transformation job uses Glue 5.0, worker type `G.1X`, two workers, timeout 10 minutes and zero automatic job retries. Glue/DQ runs are executed only for required test/evidence events; S3/Catalog resources are low-cost persistent foundations.

No custom domain or Route 53 resource is required.

## JD capabilities demonstrated

This Part provides hands-on evidence for AWS Glue, Glue Data Catalog, PySpark/Spark transformation, S3 Bronze/Silver architecture, schema normalization, data-quality engineering, source fidelity, missing-data semantics, deduplication, quarantine, troubleshooting, logs and cost-aware AWS execution.

## Evidence index

Primary machine-readable evidence is under `evidence/part-03/`, including Glue run, Catalog tables, DQ results, CloudWatch logs, payment metrics, quarantine objects, Athena zero-preservation query, catalog recrawl and final catalog state.