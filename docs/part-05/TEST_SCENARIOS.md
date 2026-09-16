# Part 5 Test Scenarios

| ID | Scenario | Expected outcome |
|---|---|---|
| TS-01 | Golden source schema matches contract | PASS |
| TS-02 | Critical numeric field missing | BLOCK |
| TS-03 | Required string empty / whitespace | QUARANTINE |
| TS-04 | Legitimate zero converted to NULL | RECON FAIL |
| TS-05 | NULL converted to zero | RECON FAIL |
| TS-06 | Optional NULL | PASS WITH METRIC |
| TS-07 | Conditional required field missing | FAIL / BLOCK |
| TS-08 | Required column absent | SCHEMA FAIL |
| TS-09 | Invalid numeric parses to NULL | DETECT / QUARANTINE |
| TS-10 | Missing reference key | REF INTEGRITY FAIL |
| TS-11 | Late event | LATE / BACKFILL PATH |
| TS-12 | Replay duplicate | DEDUP; one logical record |
| TS-13 | Equal row count but missingness differs | RECON FAIL |
| TS-14 | Missing-rate spike vs baseline | ALERT |
| TS-15 | Estimated metric presented as actual | GOVERNANCE FAIL |
| TS-16 | Part 3 transformation known defects stay fixed | REGRESSION PASS |
| TS-17 | Part 4 source-to-target counts/totals | RECON PASS |
| TS-18 | Warehouse publication gate | PUBLISHED only after PASS |
| TS-19 | Parts 1→4 acceptance chain | E2E PASS |
| TS-20 | Business outputs usable for UAT | UAT PASS |