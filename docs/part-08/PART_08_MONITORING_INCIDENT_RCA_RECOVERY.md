# Part 8 — Monitoring, Incident, RCA & Recovery

## Scope

Part 8 turns Part 7 failures into an operational reliability workflow.

Canonical chain:

`Alert → Log → Root Cause → Fix → Recovery → Regression → Prevention`

The primary incident is the Part 7 silent-data-failure signature:

`technical SUCCEEDED + required amount missing → data FAIL → Gold BLOCKED`

## Monitoring contract

Every run records technical status and data status separately.

Required telemetry:

- success / failure
- last successful run
- duration
- rows read / written / rejected
- DQ pass rate
- freshness
- retry count
- failure step
- error type

Truth-preservation telemetry also includes:

- NULL rate
- EMPTY rate
- INVALID rate
- missing-rate drift
- publication status

## Incident detection

Golden payments baseline has 2 rows, amount total `300.00`, and zero missing amount values.

The controlled failure injects one record whose required `amount` is empty. The technical run still completes, but:

- rows read = 3
- rows written = 2
- rows rejected = 1
- DQ pass rate = 2/3
- missing / empty rate increases from 0 to 1/3
- data status = `FAIL`
- publication = `BLOCKED`

This is a data incident even though technical status is `SUCCEEDED`.

## Recovery rule

The system must not infer the missing amount. Recovery starts only after an explicit corrected synthetic source record is supplied.

The controlled correction is `BAD01 = 50.00`, explicitly labeled synthetic.

After backfill:

- rows read / written = 3 / 3
- rejected = 0
- DQ pass rate = 1.0
- missing / empty / invalid rates = 0
- amount total = `350.00`
- source-to-target reconciliation = PASS
- publication = `PUBLISHED`

## CloudWatch proof boundary

Part 8 uses one temporary high-resolution `DataSuccess` custom metric, one temporary alarm, and one temporary log group.

The expected state transition is:

`DataSuccess=0 → Alarm=ALARM → corrected data + reconciliation → DataSuccess=1 → Alarm=OK`

No compute service is opened solely to prove monitoring.

The alarm and log group are deleted after evidence capture.

## Evidence

Machine-readable evidence lives in `evidence/part-08/` and README visuals in `docs/images/09-recovery/`.
