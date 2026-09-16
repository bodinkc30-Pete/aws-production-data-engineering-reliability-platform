# Part 22 — Dead-Letter, Poison-Event & Operational Routing

## Goal
Contain bad events without silently losing valid traffic, and make redrive a controlled operational action rather than an automatic loop.

## Failure taxonomy
- `PERMANENT_INVALID`: schema, contract, or unsupported-event failures. Route directly to DLQ.
- `TRANSIENT`: timeout, dependency unavailable, or throttling before the retry boundary.
- `TRANSIENT_EXHAUSTED`: repeated transient failure that reaches `max_receive_count`; classify as poison and move to DLQ.
- Unknown failures fail closed to DLQ instead of being silently dropped.

## Retry boundary
The local contract uses `max_receive_count=5`. Transient failures retry below the boundary; permanent invalid events do not consume needless retries.

The Terraform design also sets an SQS redrive policy and restricts DLQ use with `RedriveAllowPolicy=byQueue` so only the intended source queue can use this DLQ.

## Payload metadata
Every DLQ record carries original message ID, correlation ID, source queue, receive count, failure class/reason, owner, alert route, payload checksum, payload, and redrive count.

## Ownership and alert route
Permanent data-contract failures route to `data-platform-oncall`; exhausted transient failures route to `platform-oncall`. The cloud design publishes a CloudWatch DLQ alarm to an encrypted SNS topic.

## Redrive rule
Redrive is blocked unless all three controls are true:
1. correction applied,
2. validation passed,
3. owner approved.

The configured redrive rate is 25 messages/second, below the AWS `StartMessageMoveTask` limit of 500 messages/second. Redriven messages retain their original message identity and correlation metadata while incrementing `redrive_count`.

## Zero-loss reconciliation
At any point, every received message must be in exactly one terminal/active operational state:

`processed + retrying + dlq == received`

The failure lab proves this equation both before and after a corrected DLQ redrive, while valid traffic continues processing independently of poison messages.

## Infrastructure design
The standalone Terraform module defines an encrypted source queue, encrypted DLQ, `byQueue` redrive allow policy, encrypted SNS alert topic, DLQ-visible CloudWatch alarm, and a pay-per-request encrypted DynamoDB audit table with PITR and deletion protection.

## Runtime and cost truth boundary
Part 22 is validated locally, deterministically, through Terraform validation, and through remote GitHub CI. The current AWS CLI session is expired and no persistent cloud resources are approved for creation in this Part.

Therefore Part 22 does **not** claim authenticated AWS SQS/SNS/DynamoDB runtime, and incremental AWS cost remains zero.

## Safe portfolio claim
> Designed and tested poison-event containment, retry/DLQ taxonomy, controlled redrive criteria, operational ownership/alert routing, and zero-loss reconciliation with SQS-oriented Terraform and remote CI evidence.
