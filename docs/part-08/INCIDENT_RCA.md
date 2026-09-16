# Part 8 Incident RCA — Silent Data Failure

## Incident summary

A technically successful run consumed a payment record with a missing required `amount`.

Technical status: `SUCCEEDED`

Data status: `FAIL`

Publication status: `BLOCKED`

## Detection

The incident is detected by:

- required-field data-quality rule
- missing / empty-rate drift from baseline
- rejected-row count
- publication gate
- CloudWatch `DataSuccess` alarm

## Root cause

The laboratory root cause is controlled and reproducible: `01_required_numeric_null.csv` injects a missing required amount into the input.

This RCA does not claim a real upstream business-system defect.

## Why retry is not appropriate

`REQUIRED_FIELD_MISSING` is a deterministic data defect. Re-running the same unchanged input would reproduce the same failure and waste compute.

Classification: `NO_RETRY_FIX_ROOT_CAUSE`

## Corrective action

1. keep Gold publication blocked
2. obtain an explicit corrected source record
3. backfill the corrected record
4. rerun DQ
5. reconcile source and target
6. reopen publication only after reconciliation passes

## Recovery result

The controlled synthetic correction supplies `BAD01,50.00`.

Post-recovery source and target both contain 3 rows, 3 distinct transaction keys, no missing amounts, and amount total `350.00`.

Reconciliation status: `PASS`

## Prevention

- required-field contract validation
- NULL / EMPTY / INVALID rate monitoring
- missing-rate anomaly alert
- DQ publication gate
- incident runbook and regression test
