# Part 5 Test Plan

## In scope

- 23 Golden source datasets and their Part 1 contracts
- 15 Truth Preservation negative fixtures
- Part 3 transformation/DQ acceptance evidence
- Part 4 source-to-target, reconciliation, mart and publication evidence
- SQL validation examples for warehouse QA
- pytest automated regression suite

## Entry criteria

- Parts 1–4 CLOSED
- Golden datasets and contracts available
- Part 3 and Part 4 machine-readable evidence present
- pytest available on Python 3.14

## Exit criteria

- Golden contract tests pass for 23/23 datasets
- 14 intentionally invalid fixtures are detected
- 1 optional-null fixture remains valid
- missingness baseline regression passes
- source-to-target/reconciliation evidence passes
- integration/E2E acceptance chain passes
- UAT-style checks pass
- no unexpected pytest failure
- evidence, defect example, test summary and README visuals are complete
- 3-round Part closure validator passes