# Part 10 — Role Responsibility Matrix

| Role | Primary responsibility | Data scope |
|---|---|---|
| Data Owner | Approve business meaning and criticality | Domain-level governed data |
| Data Steward | Maintain definitions, quality rules, ownership and issue disposition | Governed samples and quality evidence |
| Data Engineer | Implement ingestion, transformation, reconciliation and recovery controls | Synthetic development datasets |
| Analyst | Consume approved business outputs | Approved marts/views |
| Platform Operator | Operate pipeline infrastructure and monitoring | Operational metadata and runtime evidence |
| Review Function | Review classification, lineage and control evidence | Metadata and governance artifacts |

The intended runtime model separates business consumption, stewardship, pipeline operation, and infrastructure administration. Deployment-level permissions are not presented as the target analyst or application access model.
