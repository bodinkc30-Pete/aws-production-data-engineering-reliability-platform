# Part 37 FinOps, Cost Anomaly & Resource Attribution Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn cost into a tested engineering constraint using deterministic resource attribution, budget/anomaly controls, and teardown enforcement without claiming unverified AWS billing data.

**Architecture:** A local FinOps policy engine validates mandatory tags, attributes sanitized estimated cost to workloads, evaluates budget/anomaly and always-on signals, and enforces teardown completion. Terraform provides deployable design for AWS Budgets and Cost Explorer anomaly detection; CI validates code, failure behavior, Terraform, and evidence.

**Tech Stack:** Python 3.12+, JSON policy, pytest, Terraform AWS provider, GitHub Actions.

**Spec:** `PROJECT_09_EXTENDED_ROADMAP_PHASE_2_2026-09-14.md` Part 37.

## Global Constraints
- Required failure signatures: untagged resource, unexpected always-on resource, threshold breach, teardown failure.
- Sanitized cost-control proof only; no unsupported credit or billing claims.
- Local-first; no persistent or high-cost AWS resources without explicit approval.
- Technical success does not imply verified AWS billing accuracy.

---

### Task 1: Deterministic FinOps policy engine
**Files:** Create `tests/test_part37_finops.py`, `config/finops_cost_control.json`, `src/finops/cost_control.py`.
- [ ] Write tests first for tags, ownership, budget thresholds, anomalies, always-on detection, cost attribution, teardown, and truth boundaries.
- [ ] Run tests and verify RED because Part 37 implementation does not exist.
- [ ] Implement the minimum policy engine and configuration.
- [ ] Run targeted tests until GREEN.

### Task 2: Failure lab and sanitized cost-control proof
**Files:** Create `scripts/run_part37_cost_control_proof.py`, `scripts/run_part37_failure_lab.py`, `scripts/validate_part37_finops.py`.
- [ ] Produce deterministic workload attribution evidence using sanitized synthetic cost samples.
- [ ] Prove all four required failure signatures are detected.
- [ ] Validate that evidence explicitly marks billing data as unverified/synthetic.

### Task 3: Terraform and CI design
**Files:** Create `infra/terraform/modules/finops_cost_control/*`; modify `.github/workflows/ci.yml`.
- [ ] Model required cost-allocation tags, AWS Budget threshold notification design, Cost Explorer anomaly monitor/subscription, and no-cost-by-default inputs.
- [ ] Add Part 37 test/proof/failure/Terraform/policy CI gate.
- [ ] Run terraform fmt/init/validate.

### Task 4: Documentation, evidence and closure
**Files:** Create `docs/part-37/FINOPS_COST_ANOMALY_RESOURCE_ATTRIBUTION.md`, `evidence/part-37/*`; modify `config/phase2.yaml`.
- [ ] Run targeted tests, full regression, repository hygiene and diff check.
- [ ] Commit implementation, push, and require remote CI success.
- [ ] Build 3-round evidence, set Part 37 CLOSED, rerun closure gate, commit and push.