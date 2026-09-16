# Part 10 — Security, Governance & Banking Controls

## Scope

Part 10 validates portfolio-safe security and governance controls for the Project 09 lakehouse/warehouse workflow and synthetic financial domain.

## Implemented evidence

- S3: AES256, versioning, public-access blocking and lifecycle controls.
- Glue Catalog: catalog metadata and crawler lineage evidence from authenticated AWS runs.
- Governance: business glossary, critical-data ownership, access matrix, lineage/provenance and traceability model.
- Truth Preservation: REDACTED, MISSING, UNKNOWN, ZERO, ESTIMATED and SYNTHETIC remain distinct states.
- Synthetic financial controls: banking scenarios remain explicitly synthetic and are not presented as real bank operations.
- Classification/transformation rules preserve source semantics and prohibit silent substitution of missing financial facts.
- Positive authenticated AWS reads and a real AccessDenied role-transition result provide permission-path evidence.

## Explicit boundaries

- Lake Formation is reviewed but not enforced; the portfolio does not claim otherwise.
- Secrets Manager is reviewed, but Project 09 has no deployed secret dependency.
- No customer-managed KMS key is claimed; S3 currently uses AES256 server-side encryption.
- The current Glue object policy remains broader than a production prefix-minimized target and is documented as a hardening opportunity.
