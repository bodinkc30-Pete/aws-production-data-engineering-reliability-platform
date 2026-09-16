# Part 8 Runbook — Data Incident Recovery

## Trigger

Use this runbook when technical execution and data correctness disagree, or when DQ/freshness/reconciliation alarms fire.

## Triage

1. record run ID and last successful run
2. compare technical status vs data status
3. inspect failure step and error type
4. check rows read / written / rejected
5. inspect DQ pass rate and NULL / EMPTY / INVALID rates
6. check freshness and retry count
7. keep publication blocked until data controls pass

## Retry decision

Retry only transient failures such as API timeout, HTTP 5xx, database unavailable, or throttling.

Do not retry deterministic data defects, schema drift, IAM AccessDenied, or reconciliation mismatch until the root cause changes.

## Recovery

For a missing required business fact, do not impute or infer the value.

Wait for an explicit corrected source record, backfill it, rerun DQ, then reconcile source and target.

## Verification after recovery

1. confirm the corrected record is traceable to an explicit source correction
2. rerun DQ and require `data_status = PASS`
3. compare source/target row counts and distinct business keys
4. reconcile amount totals and required-field missing counts
5. verify freshness and business-date bounds
6. run regression tests for the incident signature
7. reopen publication only after reconciliation passes

## Escalation

Escalate when the incident cannot be contained by the documented recovery path, when source truth is uncertain, when access/security controls are involved, or when repeated failures exceed the defined retry boundary.

## Prevention update

Every closed incident must create or strengthen at least one durable control: test, DQ rule, contract rule, monitor, alarm, retry policy, reconciliation check, or runbook step.

## Closure evidence

Retain Alert -> Log -> Root Cause -> Fix -> Recovery -> Reconciliation -> Regression -> Prevention evidence. Technical `SUCCEEDED` alone is never sufficient for closure.
