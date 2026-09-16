# Part 33 — Data Contract CI/CD & Breaking-Change Prevention

## Goal
Part 33 turns the Part 20 schema compatibility rules into a release gate. A contract change is not mergeable merely because JSON Schema parsing succeeds; schema compatibility, ownership, semantic-state preservation and deprecation policy must all pass.

## Versioned contract model
`contracts/order_event/releases/v1.json` and `v2.json` are accepted history. `candidate_v3_compatible.json` is the PR-style candidate. Each release records the schema path, producer, consumer owners, semantic states, superseded version and change note.

The compatible v3 schema adds only optional `source_system`. The release gate evaluates it against the full accepted history with `BACKWARD_ALL`.

## Ownership
Producer ownership is mandatory. Every declared consumer also requires an owner. A producer identity change requires explicit `reason`, `ticket` and `approved_by` metadata before the producer-change rule can pass.

## Semantic-state preservation
The states `PRESENT`, `ZERO`, `MISSING`, `UNKNOWN`, `REDACTED` and `NOT_APPLICABLE` remain distinct contract semantics. A change such as `MISSING -> UNKNOWN` is blocked even when field names and JSON types are unchanged.

This preserves the project truth rules: Missing is not Zero, and redacted/unknown states must not be silently collapsed.

## Deprecation window
A candidate that supersedes the current contract must identify the prior version and provide notice and sunset dates. Policy requires at least 30 calendar days between notice and sunset. A 14-day fixture is intentionally blocked.

## PR-style release gate
`scripts/run_part33_pr_contract_checks.py` produces a machine-readable PR result. Compatible changes return `PASS` and `merge_allowed=true`; breaking changes return `BLOCK` with traceable reasons.

The CI job `data-contract-release-policy` runs targeted tests, the PR checks, the failure lab and the Part 33 policy validator.

## Failure evidence
The required failure cases are exercised explicitly:
- removing required `amount` is blocked across accepted schema history;
- changing `amount` from number to string is blocked;
- collapsing `MISSING` into `UNKNOWN` is blocked;
- changing the producer without producer-change documentation is blocked.

## Runtime / cost boundary
This Part is a local/CI contract-governance runtime. It does not require an authenticated AWS API call or deployed registry mutation. No persistent AWS resource is created and incremental AWS resource cost is zero.

Safe portfolio claim: implemented a versioned data-contract CI/CD gate with backward compatibility, ownership, semantic-state preservation, deprecation windows and automated breaking-change prevention.
