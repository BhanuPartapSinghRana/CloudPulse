# CloudPulse architecture and implementation plan

## Scope and trust boundaries

One deployment serves one organization. Live mode reads a configured AWS account and/or Azure subscription. Demo mode constructs deterministic fixtures offline. A source discriminator separates stored data. Keep separate databases per deployment and cloud account combination. Cloud credentials stay server-side. There is no remediation API. Terraform is an independent, opt-in operator tool with its own identity.

```mermaid
flowchart LR
  U[Operator] --> W[React / TypeScript]
  W -->|same origin /api| A[FastAPI and role checks]
  A --> D[(PostgreSQL)]
  S[Single scheduler] --> C[Collection service]
  A -->|admin refresh| C
  C -->|demo only| F[Synthetic fixtures]
  C -->|read only| AWS[EC2 S3 RDS CloudWatch Cost Explorer]
  C -->|read only| AZ[ARM Azure Monitor Cost Management]
  C --> D
  S --> R[Rules and reports]
  R --> D
  R -->|optional| M[SMTP]
  G[Grafana] -->|restricted views| D
```

## Data flow

```mermaid
flowchart TD
  Read[Inventory and metric reads] --> Normalize[Normalize resource identifiers, units and UTC times]
  Bill[Paginated daily charges] --> USD[Validate currency and aggregation grain]
  Normalize --> Store[Transactional provider snapshot]
  USD --> Store
  Store --> Rules[Compare observations and billing windows]
  Rules --> Events[Persist alerts and deduplicate notifications]
  Store --> Analytics[Date and provider scoped calculations]
  Analytics --> Advice[Evidence and optional savings scenarios]
  Analytics --> UI[Dashboard and drilldowns]
  Advice --> UI
  Analytics --> Archive[Scheduled report snapshots]
  Advice --> Archive
  Archive --> Files[CSV and PDF]
```

## Implementation sequence and acceptance criteria

1. Establish the backend, persistence, roles, environment configuration and synthetic provider. Boot without cloud SDK calls. Verify demo isolation and session boundaries.
2. Implement AWS and Azure collectors. Handle pagination, missing metrics, failures and charge attribution. Verify actual adapter behavior through mock clients. Never infer a resource charge from a service total.
3. Build analytics, budget and forecasting logic, advisory rules, alert processing, SMTP and periodic report exports. Reconcile breakdowns and test missing data and rounding.
4. Build the responsive console. Include keyboard-accessible search, filters, themes, linked charts and details, inventory, recommendations, alerts, reporting and settings. Test interactions and review the running dashboard.
5. Package the stack with PostgreSQL and Grafana. Add isolated Terraform examples, CI and operational documentation. Validate locally where tools permit and record any unverified paths.

## Design decisions

- Run one API process with an in-process scheduling loop and serialized collection. Scale by separating scheduling from web replicas before adding workers. Offload blocking work from the event loop.
- Preserve unavailable observations as null. Keep the last successful data when an upstream read fails and surface freshness. Never mix sources or currencies to fill missing coverage.
- Use UTC calendar boundaries and decimal accounting. A forecast is a run-rate scenario. Savings require attributable costs and explicit assumptions. All recommendations require human review.
- Use PostgreSQL for deployment and SQLite for an isolated developer run. Schema, API contracts, runbooks and verification accompany the code.
