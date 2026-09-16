# Part 5 Test Cases

Each case records input, rule, expected outcome, automated assertion, and evidence location.

| Case | Input / rule | Automated assertion | Evidence |
|---|---|---|---|
| TC-001 | 23 Golden CSVs vs source contracts | Exact headers + required fields PASS | pytest / DQ report |
| TC-002 | 01 required numeric NULL | `REQUIRED_NUMERIC_MISSING` detected | negative report |
| TC-003 | 02 empty required string | `REQUIRED_STRING_EMPTY` detected | negative report |
| TC-004 | 03 whitespace required string | `REQUIRED_STRING_WHITESPACE` detected | negative report |
| TC-005 | 04 zero→NULL | `ZERO_TO_NULL` detected | negative + regression report |
| TC-006 | 05 NULL→zero | `NULL_TO_ZERO` detected | negative report |
| TC-007 | 06 optional NULL | remains valid | negative report |
| TC-008 | 07 conditional missing | detected | negative report |
| TC-009 | 08 required column missing | schema failure detected | negative report |
| TC-010 | 09 parse-to-NULL | detected | negative + Part 3 proof |
| TC-011 | 10 missing reference | detected | negative report |
| TC-012 | 11 late event | detected | negative report |
| TC-013 | 12 replay duplicate | detected | negative + Part 3 proof |
| TC-014 | 13 missingness mismatch | detected despite equal row count | negative report |
| TC-015 | 14 missing-rate spike | alert condition detected | negative report |
| TC-016 | 15 estimated-as-actual | governance failure detected | negative report |
| TC-017 | Part 4 23-source staging | exact row-count match | runtime validation |
| TC-018 | Part 4 reconciliation | all reconciliation checks PASS | runtime validation |
| TC-019 | Publication gate | PUBLISHED after DQ + recon PASS | runtime validation |
| TC-020 | Parts 1–4 chain | all prior acceptance evidence PASS | pytest E2E |