# Part 5 Test Strategy

## Objective

Prove that Project 09 data is not only technically processed, but also correct, complete, valid, consistent, unique, fresh, reconcilable, auditable, and truth-preserving.

## Testing principles

- Technical `SUCCESS` is not equivalent to Data `SUCCESS`.
- Missing is not zero; zero is not missing.
- Observed is not estimated; estimated values cannot be presented as actual.
- Negative tests are first-class evidence: known-bad fixtures must be detected.
- Silent data failure is treated as an incident-class defect.
- Source-to-target checks must compare both row counts and business measures.
- Publication is allowed only after applicable DQ and reconciliation checks pass.

## Test layers

1. Source contract / schema tests
2. Field requiredness and semantic-state tests
3. Transformation and normalization regression tests
4. Data Quality rules and negative tests
5. Referential integrity and reconciliation tests
6. Integration / E2E acceptance-chain tests
7. UAT-style business-output checks
8. Regression checks for defects already discovered in Parts 1–4