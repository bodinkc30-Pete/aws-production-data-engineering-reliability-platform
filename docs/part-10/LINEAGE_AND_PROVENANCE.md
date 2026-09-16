# Part 10 — Lineage & Provenance

## Layer lineage

`Source → Raw → Bronze → Silver → Gold/Mart → Evidence`

- Raw preserves the source representation for replay and audit.
- Bronze records ingestion context without redefining missingness.
- Silver applies validated normalization and routes invalid records to quarantine.
- Gold/Mart publication occurs only after quality and reconciliation gates pass.
- Evidence records what happened without replacing the underlying observed data.

## Provenance rules

- Observed and derived values remain distinguishable.
- Estimated values are labelled `ESTIMATED` and never presented as observed facts.
- `REDACTED` remains a privacy state, not a synonym for `MISSING` or `UNKNOWN`.
- Normalization decisions are traceable to a rule and source field.
- Imputation is not performed on raw business facts by default.
- Any analytical imputation must retain original value/state plus method and provenance.
