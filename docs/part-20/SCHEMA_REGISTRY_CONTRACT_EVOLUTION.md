# Part 20 — Schema Registry & Contract Evolution

## Goal
Prevent silent producer/consumer breakage as event and CDC contracts evolve.

## Contract model
The canonical `order-event` contract is versioned under `contracts/order_event/`.
Version 1 is the baseline. Version 2 adds nullable `currency` and is an additive change.
The production compatibility policy is `BACKWARD_ALL`.

AWS Glue Schema Registry is the cloud design target. It supports JSON schemas and multiple compatibility modes.
The first registered version becomes the initial checkpoint; later registrations are compatibility checked.

## Compatibility policy
CI recognizes the eight Glue modes: NONE, DISABLED, BACKWARD, BACKWARD_ALL,
FORWARD, FORWARD_ALL, FULL and FULL_ALL.

Project 09 deliberately chooses BACKWARD_ALL for this contract so a proposed version
must remain readable against the full accepted history, not only the immediately prior version.

The local compatibility gate is intentionally conservative for required business fields:
required-field removal, required-field optionalization and shared-field type changes are breaking.
## Consumer validation
Consumers validate required fields and primitive JSON types before processing.
Unknown producer fields are ignored by default so an additive producer change does not break an older tolerant consumer.
JSON object field order is non-semantic; reordering alone is accepted.

This tolerance does not weaken truth rules: a missing required amount is not interpreted as zero,
and an amount encoded as a string is not silently coerced to a number.

## Rollback rule
A candidate contract is registered only after local tests and the CI contract gate pass.
If compatibility fails, the producer must stay on the last accepted schema version.
The rejected candidate does not become the registry checkpoint.

Registry checkpoint changes are treated as governed operations, not a shortcut around a failed compatibility gate.
Deleting schema versions is also not used as an automatic rollback mechanism because schema/version deletion is permanent.

## Failure evidence
Part 20 proves four requested behaviors: removed required field is rejected,
incompatible type change is rejected, reordered/optional fields remain compatible,
and a tolerant consumer accepts an unknown new field.
The compatibility matrix records these outcomes across all supported modes.
## Runtime and cost boundary
The Terraform module validates the Glue registry/schema design locally.
No persistent Glue Schema Registry resources are created while the AWS CLI session is expired
and persistent cloud creation has not been separately approved.

Therefore Part 20 may claim local-compatible contract evolution, deterministic compatibility/failure evidence,
and remote GitHub CI proof after that run succeeds. It must not claim authenticated AWS Glue Schema Registry runtime.

## Primary evidence
- `evidence/part-20/compatibility_matrix.json`
- `evidence/part-20/failure_lab.json`
- `evidence/part-20/policy_validation.json`
- `evidence/part-20/part20_pytest.xml`
- `evidence/part-20/part20_full_regression.xml`
- `evidence/part-20/part20_validation_3round.json`
- `evidence/part-20/remote_ci.json`
- `evidence/part-20/cost_teardown.json`
