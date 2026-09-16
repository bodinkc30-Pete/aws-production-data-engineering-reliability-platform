# Part 10 — Classification & Transformation Rules

## Portfolio classifications

- Customer and creator identifiers use synthetic/tokenized identifiers.
- Account identifiers are synthetic only.
- Card-related identifiers use synthetic tokens.
- Location data is generalized rather than a personal address.
- Live authentication material is forbidden from repository evidence.

## Transformation rules

- Privacy removal is represented as `REDACTED`.
- `REDACTED` is not converted to `MISSING`, `UNKNOWN`, or empty text.
- Observed zero remains `ZERO`; it is not treated as missing.
- Derived analytical values are labelled `ESTIMATED` and retain provenance.
- Generated test values remain labelled `SYNTHETIC`.

These rules align the Part 1 classification inventory with the Truth Preservation semantic-state model.
