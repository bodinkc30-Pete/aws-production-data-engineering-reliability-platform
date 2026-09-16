# Change summary
Describe the engineering change and the evidence it affects.

## Change risk classification
- [ ] LOW — docs/tests/refactor with no runtime or data-contract behavior change
- [ ] MEDIUM — pipeline/query/schema-compatible behavior change with bounded rollback
- [ ] HIGH — IaC, security, data contract, destructive migration, publication gate, or production-style control change

## Required checks
- [ ] Tests added or updated where behavior changed
- [ ] Full relevant regression passes
- [ ] Repository hygiene / sensitive-data scan passes
- [ ] Terraform fmt/validate passes when IaC changes
- [ ] Truth Preservation semantics remain intact
- [ ] Missing values are not silently converted to zero
- [ ] Synthetic data remains clearly labeled synthetic
- [ ] README/docs/evidence updated when required
- [ ] AWS cost/resource impact reviewed
- [ ] Temporary AWS resources are torn down after evidence capture

## Risk and recovery
Describe failure modes, rollback/recovery steps, monitoring/guardrails, and why the selected risk class is appropriate.
