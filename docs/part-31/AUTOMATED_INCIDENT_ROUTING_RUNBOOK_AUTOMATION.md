# Part 31 — Automated Incident Routing & Runbook Automation

## Claim boundary

Part 31 proves deterministic incident routing, severity validation, ownership, runbook attachment, duplicate suppression, retry-storm control, and safe remediation boundaries. It also validates an EventBridge → SNS routing design with SQS DLQ protection through Terraform.

Authenticated AWS incident routing is not claimed. The current AWS session is expired and no persistent Part 31 resources are applied.

## Routing model

Incoming incidents are normalized into a P09 incident envelope and classified from impact signals rather than trusting caller-supplied severity. A mismatched asserted severity is blocked before notification routing.

- SEV1: security impact or confirmed data loss.
- SEV2: customer impact or pipeline unavailable.
- SEV3: an upstream-confirmed breach (reach_detected) or repeated degradation. Part 31 does not reinterpret metric direction; the monitoring/DQ layer owns breach semantics.
- SEV4: informational/non-breaching operational event.

Ownership is category-based and every route includes an explicit runbook path. SEV1/SEV2 use the critical SNS route, SEV3 the warning route, and SEV4 the information route.

## Delivery and noise controls

The deterministic router fingerprints incidents by category, signal, resource, environment, and computed severity. Duplicate notifications inside the configured cooldown are suppressed while preserving ledger evidence.

Target delivery uses a bounded three-attempt model. Exhausted delivery is represented as a DLQ event instead of an infinite retry loop. Repeated retry attempts cross a separate storm threshold and are quarantined.

The Terraform module mirrors this with EventBridge rules, SNS topics, retry policy, and an SQS dead-letter queue. Current AWS documentation states that EventBridge targets support configurable retry policy and SQS DLQs for undelivered events; SNS subscriptions support filtering when downstream subscribers need selective delivery.

## Safe remediation boundary

Only observation/reversible operational actions are eligible for automatic execution: health-check retry, metadata-cache refresh, and opening an incident ticket.

Production data replay, DLQ redrive, schema alteration, data deletion, Terraform apply, and disabling security controls require explicit human approval. Even after approval, the routing engine marks them for manual execution and never auto-executes them.
