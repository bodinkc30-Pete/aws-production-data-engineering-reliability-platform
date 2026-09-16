# Part 10 — Data Access Matrix

| Role | Raw | Curated | Gold/Marts | Governance Metadata | Intended Use |
|---|---|---|---|---|---|
| Pipeline runtime | Required source paths | Required transform paths | Publish paths | Catalog metadata | Execute controlled data processing |
| Data engineer | Diagnose/replay | Build and validate | Validate outputs | Lineage and quality evidence | Engineering and recovery |
| Analyst | No direct source dependency | Limited when justified | Primary analytical surface | Glossary/definitions | Consumption and reporting |
| Data steward | Review exceptional records | Review quality states | Validate governed outputs | Ownership and semantic states | Data-quality governance |
| Security reviewer | No business-data dependency | No business-data dependency | No business-data dependency | Control/evidence review | Security assurance |

## Design rules

- Access is role- and purpose-based; broad access is not treated as the target state.
- Synthetic financial identifiers remain labeled synthetic and portfolio-safe.
- Raw truth is preserved; curated access must not hide missing/invalid-state provenance.
- Production implementation should narrow runtime object scope further where feasible.
