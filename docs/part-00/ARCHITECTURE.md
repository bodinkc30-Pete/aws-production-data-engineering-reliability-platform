# Project 09 — AWS Production Data Engineering & Reliability Platform
## Target Architecture — Part 0 Design Baseline

```mermaid
flowchart TD
  A[Files / API / DB / Event Streams] --> B[Amazon S3]
  B --> B1[raw]
  B --> B2[bronze]
  B --> B3[silver]
  B --> B4[gold]
  B --> B5[rejected / quarantine]
  B3 --> C[AWS Glue Catalog + Glue / PySpark]
  C --> D[Data Contracts + DQ + Reconciliation + Automated Tests]
  D -->|publish allowed| E[Amazon Redshift staging / core / marts / audit / control]
  D -->|quality or reconciliation fail| B5
  E --> F[Business Data Products]
  C --> G[CloudWatch Logs / Metrics]
  E --> G
  G --> H[Alert → Incident → Diagnose → RCA → Recovery]
  H --> I[Regression Test + Prevent Recurrence]
  I --> C
  J[IAM / KMS / Secrets / Governance / Lineage] -. controls .-> B
  J -. controls .-> C
  J -. controls .-> E
  K[Terraform + CI/CD] -. provisions / validates .-> B
  K -. provisions / validates .-> C
  K -. provisions / validates .-> E
```

## Domain use cases
- **Anchor:** Retail / E-commerce / Vending / Payment, preserving SUN VENDING JD evidence.
- **Expansion:** Synthetic Banking / Financial transaction, settlement, account and lending/deposit concepts.
- The architecture is intentionally reusable across industries; domain datasets prove transferability rather than define the project name.

## Design rules
1. Gold publication can be blocked by failed mandatory DQ/reconciliation.
2. Rejected/quarantined data remains traceable with run ID, reason and payload reference.
3. Retry is limited to transient failures; permanent schema/data/permission failures fail or quarantine.
4. Every significant incident must yield RCA plus a test, guardrail, monitor or runbook improvement.
5. No AWS service is considered implemented until runtime evidence exists in the appropriate later Part.

---

## Truth-preservation control plane

The architecture treats semantic missingness as data, not noise:

`Source → immutable Raw/Bronze + audit metadata → profiling/contracts → non-destructive normalization → DQ/reconciliation publication gate → Silver/Gold/Redshift`

Controls distinguish `NULL`, empty strings, whitespace-only values, legitimate zero/false, unknown, not-applicable, delayed, invalid, redacted, estimated and synthetic states. Missing Critical Required data blocks trusted publication even if the technical job itself succeeds. Imputation, if justified in a downstream analytical/ML layer, must retain provenance and never overwrite the only raw observed state.
