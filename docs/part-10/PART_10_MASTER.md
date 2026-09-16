# Part 10 — Governance & Financial Data Controls

Status: IN PROGRESS

## Proven controls

- Project data is synthetic and portfolio-safe by design.
- S3 infrastructure defines public-access blocking, server-side encryption, versioning, lifecycle retention, and six lake zones.
- Glue Catalog captures Bronze/Silver schemas and crawler provenance.
- Glue crawler lineage is enabled.
- Silver schemas preserve raw values, value-status fields, quality errors, and record keys.
- Lake Formation enforcement is not claimed because current catalog evidence shows it is not registered for Lake Formation.
- Truth-preservation states keep `REDACTED`, `MISSING`, `UNKNOWN`, `ESTIMATED`, and `ZERO` distinct.

## Governance artifacts

See `BUSINESS_GLOSSARY.md`, `CRITICAL_DATA_OWNERSHIP.md`, `LINEAGE_AND_PROVENANCE.md`, and `BANKING_GOVERNANCE_SIMULATION.md`.
