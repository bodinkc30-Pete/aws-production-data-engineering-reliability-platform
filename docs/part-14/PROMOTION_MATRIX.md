# Part 14 Promotion Matrix

| Source | Target | Allowed | Approval | Data policy |
|---|---|---:|---|---|
| DEV | TEST | Yes | Required at TEST boundary | Synthetic only |
| TEST | PROD | Yes | Required at PROD boundary | Synthetic only |
| DEV | PROD | No | N/A | Blocked |
| TEST | DEV | No | N/A | Blocked |
| PROD | TEST | No | N/A | Blocked |

## Environment naming

| Environment | Resource prefix | Variable namespace |
|---|---|---|
| DEV | `p09-dev` | `P09_DEV_*` |
| TEST | `p09-test` | `P09_TEST_*` |
| PROD | `p09-prod` | `P09_PROD_*` |

## Safety rules
- no environment may reference another environment's variable namespace
- no environment may declare a cross-environment data reference
- TEST and PROD require explicit promotion approval
- production identifiers must never appear in DEV configuration
- all portfolio data remains synthetic
