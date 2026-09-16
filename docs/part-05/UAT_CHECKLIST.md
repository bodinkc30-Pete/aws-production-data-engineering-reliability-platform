# Part 5 UAT-Style Checklist

- [ ] All 23 Golden source datasets conform to their contracts.
- [ ] Required fields remain populated after transformation.
- [ ] Legitimate zero values remain zero and are not treated as missing.
- [ ] Optional NULL is accepted where the contract permits it.
- [ ] Known invalid fixtures are detected with the expected rule.
- [ ] Duplicate and replay cases are detected.
- [ ] Late records are identified for backfill / late-arrival handling.
- [ ] Source-to-target row counts reconcile.
- [ ] Critical business totals reconcile.
- [ ] Required reference keys resolve.
- [ ] Business marts contain usable outputs.
- [ ] Publication gate is PUBLISHED only after DQ + reconciliation PASS.
- [ ] Synthetic / estimated values are clearly distinguished from observed actuals.
- [ ] No real credentials or production bank data are included in evidence.
- [ ] Regression suite passes after fixes from earlier Parts.

The machine-readable UAT result is stored in `evidence/part-05/uat_report.json`.