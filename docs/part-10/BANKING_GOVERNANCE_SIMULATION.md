# Part 10 — Synthetic Banking Governance Simulation

## Scope

The financial datasets in Project 09 are synthetic portfolio scenarios, not records from a real bank or regulated production system.

## Governed flows

- Customer → Account → Transaction
- Transaction → Payment → Settlement
- Account → Daily Balance
- Customer → Loan → Repayment
- Transaction → Card Transaction using synthetic token values only

## Control expectations

- Business keys and applicable monetary amounts are reconciled across related flows.
- Missing monetary facts are not silently converted to zero.
- Estimated values remain distinguishable from observed values.
- Customer/account identifiers are synthetic; card data uses synthetic tokens rather than real card numbers.
- Publication is blocked when Critical Required fields fail validation.
- Recovery uses corrected source facts and post-recovery reconciliation rather than invented values.

These controls simulate enterprise/financial data-governance thinking without claiming real banking production ownership or regulatory submission experience.
