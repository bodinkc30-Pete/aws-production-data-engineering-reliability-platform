# Final Production-Style Runbook

## Normal-run verification
1. confirm expected source set and business date
2. verify raw fidelity before transformation
3. run transformation and DQ controls
4. reconcile source/target rows, keys and monetary totals
5. publish only when technical status and data status both pass

## Incident triage
Record run ID, last successful run, failure step, rows read/written/rejected, DQ rates, freshness and retry count.

Technical `SUCCEEDED` does not override a data-quality or reconciliation failure.

## Retry boundary
Retry transient service failures only. Do not retry deterministic data defects, schema problems, denied permissions or reconciliation mismatches until the cause changes.

## Recovery
For missing required business facts, wait for an explicit source correction. Backfill the corrected record, rerun DQ and reconciliation, then reopen publication.

## Closure checks
- DQ PASS
- reconciliation PASS
- required fields complete
- regression signature PASS
- recovery evidence retained
- prevention control added or strengthened

## Escalation
Escalate uncertain source truth, repeated failures, unresolved security/access issues or conditions outside the documented recovery boundary.
