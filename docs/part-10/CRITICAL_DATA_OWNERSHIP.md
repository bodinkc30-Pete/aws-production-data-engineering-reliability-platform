# Part 10 — Critical Data Ownership

## Ownership model

| Domain | Critical elements | Data Owner | Data Steward | Control expectation |
|---|---|---|---|---|
| Orders | order_id, product_id, quantity, gross_amount | Commerce Data Owner | Commerce Data Steward | Required fields block publication when missing |
| Transactions | transaction_id, account_id, amount, state | Financial Data Owner | Transaction Data Steward | Preserve observed amount/state and business key |
| Payments | payment_id, transaction_id, amount | Payments Data Owner | Payments Data Steward | Missing amount is never converted to zero |
| Settlements | settlement_id, payment_id, settlement_amount | Finance Operations Owner | Settlement Data Steward | Reconcile payment-to-settlement totals |
| Accounts | account_id | Financial Data Owner | Account Data Steward | Synthetic identifiers only in portfolio data |
| Customers | customer_id | Customer Data Owner | Privacy/Data Steward | Synthetic/tokenized identifier only |
| Card transactions | card_txn_id | Payments Data Owner | Payments Data Steward | No real card number; tokenized synthetic value only |
| Loans | loan_id | Lending Data Owner | Lending Data Steward | Synthetic financial scenario only |

## Accountability rules

- Owners approve business meaning, criticality, and publication expectations.
- Stewards maintain definitions, quality rules, lineage, and issue disposition.
- Engineering implements controls but does not redefine business facts silently.
- Critical Required failures block or quarantine according to the project Truth Preservation standard.
