# Part 10 — Business Glossary

## Truth-preservation semantic states

| State | Meaning | Governance rule |
|---|---|---|
| MISSING | Value not present or not known | Never convert to zero automatically |
| EMPTY_STRING | Present string with zero length | Distinct from missing |
| WHITESPACE_ONLY | String contains only whitespace | Invalid for required business text |
| ZERO | Observed numeric zero | Valid observation when allowed |
| UNKNOWN | Explicitly unknown | Distinct from missing and false |
| NOT_APPLICABLE | Field does not apply | Must not be treated as data defect |
| NOT_COLLECTED | Source did not collect | Preserve source state |
| SOURCE_DELAYED | Expected but not arrived | Monitor freshness/arrival |
| INVALID | Value violates a rule | Quarantine or fail by criticality |
| REDACTED | Value intentionally removed for privacy | Never classify as missing/unknown |
| ESTIMATED | Derived rather than observed | Keep provenance and label clearly |
| SYNTHETIC | Generated test value | Portfolio/test use only |
