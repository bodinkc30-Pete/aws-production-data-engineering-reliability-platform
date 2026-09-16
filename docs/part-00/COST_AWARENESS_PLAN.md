# AWS Cost-Awareness Plan

Project 09 optimizes for **credible evidence per unit cost**, not for maximizing the number of AWS services.

## Rules
1. Tag project resources with project, environment and owner-purpose metadata where supported.
2. Use bounded synthetic datasets for normal development; scale tests increase deliberately (100K → 1M → 10M+ only when affordable).
3. Prefer serverless/on-demand or short-lived resources when they satisfy the evidence requirement.
4. Stop/delete temporary or provisioned resources when evidence is complete and retention is unnecessary.
5. Review bytes processed, runtime, storage, Glue/Redshift usage and other measurable cost drivers in Part 9.
6. Terraform plans must make resource scope reviewable before deployment.
7. Optional services such as EMR, Iceberg, MWAA, DMS/CDC or deeper Lake Formation are added only when they prove a target capability not already demonstrated more simply.
8. Screenshots must not expose billing identifiers, account IDs where sensitive, credentials or personal information.

## Acceptance
Later Parts must record cost-relevant choices and, where available, before/after performance-cost tradeoffs. Part 0 establishes the control policy; it does not claim actual AWS spend or savings.
