# Part 30 — Data Observability SLI / SLO / Error Budgets

## Goal
Turn monitoring signals into explicit, measurable service expectations with evidence-backed actions.

## SLI contract
- Freshness: latest-data lag must be <= 60 minutes.
- Completeness: expected-record coverage must be >= 99%.
- Accuracy: valid-record ratio must be >= 99.5%.
- Volume: observed/expected volume ratio must stay within 0.80–1.20.
- Pipeline availability: scheduled pipeline run success must be 100% per period.

Each raw SLI is evaluated per observation period. The SLO is the percentage of periods that satisfy that SLI threshold over the evaluation window.

## SLO and error budget
Freshness, completeness, accuracy and volume use a 95% SLO in the deterministic 20-period proof, allowing one bad period. Pipeline availability uses 99%, allowing zero bad periods in a 20-period window.

Error budget is not a replacement for raw threshold checks. The project records both threshold breaches and window-level budget consumption. Burn rate is observed error fraction divided by allowed error fraction.

## Truth boundary
Pipeline availability is a technical SLI. Freshness, completeness, accuracy and volume are data SLIs. A successful pipeline run does not make bad data healthy; technical and data status are reported separately.

## Degradation and alert policy
A metric can remain inside its hard threshold while repeatedly approaching the boundary. Three consecutive near-threshold periods create a `DEGRADING` signal without consuming error budget.

Repeated identical breach notifications are deduplicated with a three-period cooldown. Suppression removes notification noise only; every event remains in the breach timeline.

Actions are explicit:
- `HEALTHY` → no action.
- `DEGRADING` → open investigation without paging.
- `BUDGET_EXHAUSTED` → escalate owner and freeze risky changes.
- `SLO_BREACH` → page owner, block publication and start RCA.
- duplicate alerts inside cooldown → suppress notification but keep evidence.

## Evidence
Part 30 emits `slo_dashboard_card.json`, `breach_timeline.json`, `action_policy.json` and `failure_lab.json`. Tests prove freshness breach, DQ-rate breach, repeated degradation and noisy-alert suppression.

## Portfolio-safe claim
Implemented deterministic data-observability controls covering five SLIs, SLO compliance, error budgets, burn rate, proactive degradation detection, alert deduplication, breach timelines and action policy with CI regression proof.

**Truth rule:** Technical success does not imply Data success; a technically successful pipeline can still breach freshness, completeness, accuracy or volume SLOs.
