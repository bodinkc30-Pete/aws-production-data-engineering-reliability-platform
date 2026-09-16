# Part 19 — CDC Engineering with AWS DMS

## Scope
Part 19 demonstrates change-data-capture behavior for INSERT, UPDATE, and DELETE without relabeling batch snapshots as CDC.

The local-compatible engine models an ordered change stream with a durable change-id ledger and a separate recovery checkpoint. The DMS infrastructure is validated as design only because the current AWS session is expired and DMS runtime would create billable infrastructure.

## Source and target contract
- Source engine: PostgreSQL.
- Target engine: PostgreSQL.
- Migration type: CDC only.
- Target tables are assumed to be pre-created/backfilled, so target preparation is `DO_NOTHING`.
- Required business key: `order_id`.
- Required columns: `order_id`, `status`, `amount`.
- Supported changes: INSERT, UPDATE, DELETE.

## Checkpoint and restart
The checkpoint advances only after a batch reaches a committed state. A simulated crash after a side effect but before checkpoint commit leaves the checkpoint unchanged while the durable change-id ledger prevents the replay from creating a second business side effect.

This mirrors the recovery concern of AWS DMS CDC tasks: a recovery checkpoint identifies where change processing can resume, while downstream application must still preserve correctness under replay.

## Schema evolution
The contract allows additive columns while rejecting required-column removal and type changes. Additive changes are treated as compatible only when existing required fields retain their meaning and types.

Schema evolution is therefore an explicit decision path rather than an automatic assumption that every DDL change is safe.

## Reconciliation
CDC success is not inferred from task status alone. Reconciliation compares:
- row count,
- primary-key set,
- aggregate amount,
- row values,
- delete parity.

A target row that should have been deleted is reported as `missed_delete_keys`; it is not hidden by a successful transport status.

## Failure engineering
The deterministic failure lab proves:
1. connection loss does not advance state,
2. duplicate changes are idempotently ignored,
3. missed deletes are detected by reconciliation,
4. replay after a crash recovers from the last checkpoint without duplicate side effects,
5. additive schema evolution is accepted and breaking schema evolution is rejected.

## DMS design
The Terraform module defines a private DMS replication instance, PostgreSQL source and target endpoints, and a CDC replication task. Database connection material is referenced through AWS Secrets Manager ARNs; credentials are not stored in the repository.

The task design enables logging, target validation, and the DMS task recovery control table. It uses `DO_NOTHING` because this Part models CDC-only replication after target schema/backfill preparation.

## Runtime and cost boundary
Part 19 does not claim authenticated DMS execution. `aws sts get-caller-identity` currently fails because the AWS session is expired, and no cost approval was given for creating a DMS replication instance.

Therefore:
- DMS resources created for Part 19: 0
- persistent AWS resources created: 0
- incremental AWS cost from Part 19 runtime: 0
- teardown required: none

Portfolio claim: **Local-compatible CDC behavior plus validated AWS DMS design**. This is intentionally different from authenticated AWS DMS runtime.
