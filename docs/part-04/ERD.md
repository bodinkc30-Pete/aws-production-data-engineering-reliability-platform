# Part 4 ERD — Dimensional Warehouse

```mermaid
erDiagram
  DIM_DATE ||--o{ FACT_ORDER_ITEM : date
  DIM_PRODUCT ||--o{ FACT_ORDER_ITEM : product
  DIM_STORE ||--o{ FACT_SHOP_DAILY : store
  DIM_MACHINE ||--o{ FACT_VENDING_SALE : machine
  DIM_PRODUCT ||--o{ FACT_VENDING_SALE : product
  DIM_CREATOR ||--o{ FACT_CREATOR_PAYMENT : creator
  DIM_CUSTOMER ||--o{ DIM_ACCOUNT : owns
  DIM_ACCOUNT ||--o{ FACT_TRANSACTION : account
  DIM_MERCHANT ||--o{ FACT_TRANSACTION : merchant
  FACT_TRANSACTION ||--o{ FACT_CARD_TRANSACTION : transaction
  FACT_TRANSACTION ||--o{ FACT_PAYMENT : transaction
  FACT_PAYMENT ||--o{ FACT_SETTLEMENT : payment
  DIM_ACCOUNT ||--o{ FACT_ACCOUNT_BALANCE_DAILY : account
  DIM_ACCOUNT ||--o{ FACT_DEPOSIT_BALANCE : account
  DIM_CUSTOMER ||--o{ FACT_LOAN : borrower
  FACT_LOAN ||--o{ FACT_LOAN_REPAYMENT : loan
```

`dim_branch` is intentionally populated with an explicit `N/A / SOURCE_NOT_PROVIDED_NO_BRANCH_INVENTED` row because no branch field exists in the 23 source datasets. This preserves truth instead of fabricating branch data.

`fact_inventory_movement` is explicitly tagged `SNAPSHOT_DERIVED_NOT_TRUE_MOVEMENT` because its source is `machine_inventory` snapshots, not a movement event ledger.
