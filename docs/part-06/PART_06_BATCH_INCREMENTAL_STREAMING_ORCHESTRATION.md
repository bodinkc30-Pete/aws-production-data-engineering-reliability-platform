# Part 6 — Batch, Incremental, Streaming & Orchestration

## Scope

Part 6 proves scheduled-batch configuration, stateful incremental loading, watermark/checkpoint behavior, idempotent replay, late-arriving data, backfill, bounded retry, dependency management, AWS orchestration, and streaming validation.

The implementation uses a custom watermark/checkpoint model rather than Glue bookmarks. This satisfies the Master requirement of **Glue bookmarks / watermarks** without claiming a Glue bookmark implementation that was not used.

## Incremental state model

The local engine persists a watermark plus processed event IDs. A normal incremental run accepts only previously unseen records newer than the current watermark. The checkpoint is committed only after successful processing.

A simulated failure before checkpoint commit proves that the watermark remains unchanged. This prevents skipped data after a failed batch.

## Idempotency and replay

Batch 1 accepts 3 records. Replaying the same batch accepts 0 new records and classifies all 3 as duplicates. Batch 2 contains one replayed event and one new event; only the new event is accepted.

This demonstrates exactly-once-like business behavior through deterministic deduplication even though the transport itself is not claimed to provide global exactly-once delivery.

## Late data and backfill

A late record is detected and excluded from the normal incremental path. A dedicated backfill mode then accepts the late record without rewinding the current watermark.
## Missing event vs zero event

The fixtures preserve an explicit zero event separately from a missing window. The zero event is an observed business fact with value `0`; the missing window has no observed event. They are never collapsed into the same state.

This enforces the Truth Preservation invariant `Missing ≠ Zero` in incremental and streaming contexts.

## Retry and dependency management

Retry is bounded and demonstrated with a deterministic transient failure that succeeds on the third attempt. Permanent/data errors are not designed to retry forever.

Dependency checks require incremental processing and reconciliation readiness before publication. A downstream stage cannot be considered ready when its prerequisite stage has not passed.

## AWS orchestration runtime

AWS Step Functions state machine `p09-part6-orchestrator` executed successfully and returned `publication=PUBLISHED`.

EventBridge rule `p09-part6-daily-batch` was configured with `rate(1 day)` and one Step Functions target. It remained **DISABLED during evidence capture by design** to prevent unintended recurring runs and cost. The workflow itself was triggered manually for deterministic evidence.

## Streaming validation

A temporary Kinesis Data Stream used `ON_DEMAND` mode. Three records were written and all three were read back and decoded. One record represented an explicit zero event (`event_count=0`, `amount=0.0`).

The test proves transport round-trip and semantic preservation; it does not claim sustained production throughput or load testing.
## Cost and cleanup boundary

The AWS runtime was intentionally temporary. The authenticated teardown evidence captured immediately after execution shows:

- Step Functions state machines remaining: 0
- EventBridge rules remaining: 0
- Kinesis streams remaining: 0
- Part 6 IAM roles remaining: 0
- Part 6 temporary S3 objects remaining: 0
- Cleanup errors: 0

The AWS CLI login session expired later, after the teardown evidence had already been written. The repository therefore distinguishes **authenticated teardown evidence at runtime** from any later live-query capability.

## Evidence

- `evidence/part-06/local_incremental_proof.json`
- `evidence/part-06/orchestration_execution.json`
- `evidence/part-06/schedule_evidence.json`
- `evidence/part-06/streaming_evidence.json`
- `evidence/part-06/aws_teardown_final.json`
- `evidence/part-06/part6_test_summary.json`
- `evidence/part-06/pytest-junit.xml`

All portfolio data remains synthetic. No production banking data is claimed.
