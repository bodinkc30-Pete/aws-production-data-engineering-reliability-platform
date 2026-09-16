# Defect Example — Legitimate Zero Converted to NULL

- **Defect ID:** P09-DQ-004
- **Severity:** High
- **Dimension:** Truth Preservation / Reconciliation
- **Fixture:** `04_zero_incorrectly_to_null.csv`
- **Business risk:** zero ad spend or zero transaction value can be misread as missing data, changing aggregates, ratios, alerts, and downstream decisions.
- **Expected:** source `0` remains numeric zero in the target.
- **Actual bad pattern:** target becomes NULL while source is `0`.
- **Detection:** source-vs-target semantic comparison, not row-count comparison alone.
- **Containment:** block publication when the field is critical or the reconciliation check fails.
- **Fix:** preserve zero through parsing/normalization; never use blanket `COALESCE(value,0)` for unknown/missing states.
- **Regression:** Part 3 Athena evidence proves legitimate zero remains present; Part 5 negative fixture asserts zero→NULL is detected.
- **Prevention:** explicit Value Status taxonomy + missingness profile + regression test in pytest.

This defect demonstrates why equal row counts do not prove data correctness.