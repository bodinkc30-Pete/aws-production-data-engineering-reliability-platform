
# Part 21 — Replay, Backfill & Reprocessing Framework

## Goal
Historical correction is a controlled production operation, not an ad-hoc rerun.

## Control flow
1. A replay request receives a unique `replay_id`, inclusive date range, optional business-key filter, and expected checkpoint.
2. Invalid or oversized ranges are rejected before processing.
3. Active replay scopes are checked for date/key overlap. An overlapping operation is rejected instead of racing another replay.
4. The expected checkpoint is compared with the live checkpoint. A stale snapshot is rejected.
5. Only records inside the approved date/key scope are selected.
6. Output is upserted by business key, making a repeated replay idempotent at the published-table level.
7. Exact post-backfill reconciliation checks row count, key set, row values, and aggregate amount.
8. A successful replay restores the normal ingestion checkpoint rather than rewinding it.
9. The audit ledger records success or failure with scope, checkpoint, counts, and reconciliation result.

## Failure behavior
- Overlapping replay: reject before mutation.
- Duplicate output: business-key upsert prevents a second physical row.
- Partial backfill: output is not committed and normal checkpoint remains unchanged.
- Wrong date range: reject before selection.
- Stale checkpoint: compare-and-swap guard rejects the request.

An explicit business zero remains an observed zero. It is never converted to missing data during replay or reconciliation.

## AWS design boundary
The optional AWS control plane uses DynamoDB pay-per-request tables for the replay audit ledger and overlap locks. Point-in-time recovery is enabled and deletion protection defaults to true.

No Part 21 DynamoDB resources were applied because the AWS CLI session is expired and persistent cloud resources require explicit cost approval. The implementation claim is therefore local-compatible replay behavior plus deterministic failure evidence and remote CI proof, not authenticated AWS replay runtime.

## Evidence
- `evidence/part-21/failure_lab.json`
- `evidence/part-21/policy_validation.json`
- `evidence/part-21/part21_pytest.xml`
- `evidence/part-21/part21_full_regression.xml`
- `evidence/part-21/repository_hygiene.json`
- `evidence/part-21/cost_teardown.json`
- `evidence/part-21/remote_ci.json`
- `evidence/part-21/part21_validation_3round.json`
