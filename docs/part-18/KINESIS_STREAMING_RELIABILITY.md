# Part 18 — Kinesis Streaming Reliability v2

## Status and claim boundary

Part 18 upgrades the Part 6 Kinesis round-trip proof into a failure-aware streaming reliability design.
The executable reliability behavior is local-compatible and deterministic; the Kinesis/DynamoDB/CloudWatch infrastructure is Terraform-validated design only until authenticated AWS runtime is available.

No claim is made that Part 18 created or exercised a live Kinesis stream in AWS.

## Reliability architecture

`Producer → Kinesis Data Stream → shard consumer → idempotency ledger → business side effect → checkpoint`

The design uses a provisioned two-shard stream so partition distribution and hot-shard behavior are explicit and reviewable.
Retention is bounded to 24 hours by default to keep a finite replay window and limit future runtime cost.

## Partition-key strategy

The partition key is `tenant_id:entity_id`.
It is stable for a business entity, preserving per-entity ordering, while requiring many entity IDs so traffic is distributed across shards.
A deterministic MD5-based local shard simulation is used only to test distribution behavior; it does not claim to reproduce a live AWS shard map.

## Checkpoint and crash recovery

Checkpoints are maintained per shard and commit only after a successful batch.
The idempotency ledger is separate from the checkpoint because a consumer can crash after producing a side effect but before checkpointing.
On restart, replay from the previous checkpoint is expected; event IDs already in the ledger do not produce a second business side effect.

If checkpoint state is lost while the idempotency ledger remains, recovery replays retained records from the stream and rebuilds the checkpoint without duplicating side effects.
The replay boundary is always constrained by stream retention.

## Late events

Event time is compared with the maximum event time observed by the consumer.
Records later than the configured five-minute allowance are still processed but are explicitly classified as late with `late_by_seconds` evidence.
Late is therefore not treated as missing and is not silently discarded.

## Lag and hot-shard detection

`GetRecords.IteratorAgeMilliseconds` is the primary consumer-lag metric.
The design alarms when iterator age reaches 50% of the configured retention window.
Shard-level IncomingRecords, IncomingBytes, read throttles, write throttles and iterator age are enabled for diagnostics.

Local hot-shard simulation flags either more than 1,000 records/second on a simulated shard or more than 60% of records concentrated on one shard.

## Terraform design

The standalone `kinesis_reliability` module defines:
- encrypted provisioned Kinesis Data Stream;
- 24-hour default retention with an explicit 24–168 hour validation boundary;
- PAY_PER_REQUEST DynamoDB checkpoint and deduplication tables;
- deduplication TTL support;
- iterator-age and read/write-throttle CloudWatch alarms;
- enhanced shard-level metrics.

## Failure proof

The deterministic failure lab covers duplicate delivery, late data, consumer crash before checkpoint, recovery replay, checkpoint loss and a deliberately hot partition.
Metrics capture processed records, duplicate replays, late events, replay duplicates, hot shards and iterator-age retention ratio.

## Cost and runtime boundary

Part 18 does not apply the Terraform module while the AWS session is unavailable.
Therefore no Part 18 Kinesis, DynamoDB or CloudWatch resources are created and incremental AWS runtime cost remains zero.
When a bounded authenticated run is later approved and credentials are valid, teardown must verify the stream and state tables are deleted before runtime proof can be claimed closed.

## Official behavior references

AWS Kinesis documentation states that producer and consumer retries can cause duplicate record processing, that partition keys determine shard placement, and that iterator age is the primary consumer-lag signal.
The implementation intentionally models those delivery semantics instead of claiming exactly-once transport.
