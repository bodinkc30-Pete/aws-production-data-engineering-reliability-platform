# Part 17 — Event-Driven S3 Ingestion with Queue Buffering

## Claim boundary

Part 17 implements and tests the event-ingestion behavior locally and validates the Terraform design without creating persistent AWS resources. AWS authenticated runtime remains NOT RUN because the local AWS session is expired.

## Event path

`S3 raw/ object create -> EventBridge -> SQS processing queue -> idempotent consumer`

Two failure buffers are intentionally separate:

1. EventBridge delivery DLQ captures events EventBridge cannot deliver to the SQS target.
2. Consumer DLQ captures messages that were delivered to SQS but repeatedly fail processing.

The processing queue uses bounded visibility timeout and a redrive policy. EventBridge delivery uses bounded event age and retry attempts.

## Delivery truth

S3 notifications are treated as at-least-once and unordered. Duplicate and out-of-order events are expected operating conditions, not exceptional assumptions.

## Idempotency and ordering

The stable deduplication key is SHA-256 over bucket, object key, version ID, sequencer, and detail type. EventBridge envelope ID is deliberately excluded so duplicate envelopes for the same S3 object event converge on the same key.

For the same object identity, the stored latest S3 sequencer is compared as a hexadecimal number. An older or equal sequencer is ignored. The idempotency record is committed only after processing succeeds, so transient failures remain retryable.

The deterministic test double is in memory. The infrastructure design includes a DynamoDB pay-per-request idempotency table with TTL for a durable implementation.

## Queue safety

The module requires a customer-managed KMS key ARN for all EventBridge-facing SQS queues. It does not silently fall back to an AWS-owned queue key. EventBridge queue policies grant only `sqs:SendMessage` and are scoped by the rule SourceArn.

The consumer DLQ redrive allow policy permits only the processing queue. Main queue messages are retained four days; DLQ messages are retained fourteen days for investigation/redrive.

## Cost and teardown

No Part 17 AWS resources were created. Therefore there is no Part 17 cloud teardown action or incremental AWS resource cost in this closure evidence. The Terraform module is design/validation evidence until an authenticated AWS session and an approved customer-managed KMS key are available.
