# Database schema and accounting

[SQLAlchemy models](../backend/app/db.py) are the schema source. On first startup `Base.metadata.create_all` creates missing tables. It does not migrate existing columns. Before deploying schema changes, back up PostgreSQL and supply a reviewed migration. Application timestamps are stored as UTC without timezone offsets. The API emits UTC observation timestamps with a trailing Z.

```mermaid
erDiagram
    users ||--o{ sessions : authenticates
    users ||--o{ receipts : reads
    alerts ||--o{ receipts : acknowledged
    sync_status ||--o{ resources : tracks
    sync_status ||--o{ charges : bills
    resources |o--o{ samples : observed
    resources |o--o{ charges : attributed
    reports {
      int id PK
      string mode
      string kind
      date start
      date end
      datetime generated
      json rows
    }
    resources {
      string mode PK
      string provider PK
      string rid PK
      string status
      float cpu
      float memory
      float storage
      numeric bytes_used
      json tags
      datetime observed
    }
    charges {
      string mode PK
      string provider PK
      date day PK
      string service PK
      string rid PK
      numeric amount
      boolean estimated
    }
    samples {
      string mode PK
      string provider PK
      string rid PK
      datetime at PK
      float cpu
      float memory
      float storage
      string status
    }
```

The diagram shows logical joins. History may outlive a resource, so there is no cascade from the latest inventory. A demo guest shares read receipts with other guest sessions. Authenticated users have separate receipt keys.

| Table | Key | Purpose |
|---|---|---|
| users | name | Role and Argon2 password hash |
| sessions | digest | User and eight-hour expiry. Only a token digest is persisted |
| sync_status | mode, provider | Last attempt, inventory success, billing success and warnings |
| resources | mode, provider, rid | Latest inventory with service, region, tags, attachment state and optional measurements |
| samples | mode, provider, rid, at | Observation history. Samples over 181 days old are pruned during collection |
| charges | mode, provider, day, service, rid | Daily USD amounts at NUMERIC(24,10) precision. Empty rid means unattributed |
| alerts | id | Signal key, source, severity, detail, creation, resolution and email time |
| receipts | name, alert_id | Per-user read marker |
| reports | id | JSON table snapshot unique by mode, kind and period |
| demo_revision | version | Synthetic fixture revision. A new revision refreshes only demo history |

Billing, archived reports and alert history have no automatic expiry. Establish retention and backup policies before live use. Expired sessions are removed on login. Monitor database disk use. The two Grafana views aggregate by provider and UTC day or hour. Their legends include the source mode.

## Collection and calculations

- One scheduler runs a pass at startup and sleeps the configured interval after each pass. Demo history initializes once and rolls forward by UTC date. A process lock rejects overlapping refresh requests. Each cloud inventory is replaced in its own transaction after complete enumeration. A failed inventory read records a warning and keeps prior rows. A failed billing read leaves previous charges intact.
- First billing reads cover up to 180 days. Later reads typically refresh the last 14 complete days, widening after interruptions. Returned dates replace their prior charges. A missing date is never presumed to mean zero. Late revisions beyond this window require an operator backfill or new database. USD is the sole currency. Non-USD batches are rejected. December and January are separate month buckets.
- The provider filter scopes the dashboard. The current-month budget always covers the entire workspace. For each active provider, a day with at least one billing row counts as observed. A forecast requires every provider to have rows for every elapsed day. The calculation is month-to-date spend divided by elapsed days times days in the month. Provider delays, incomplete days and seasonal patterns limit its usefulness.
- Daily charts show billed dollars. Weekly points combine up to seven days starting at the selected range boundary. Month buckets include only the selected dates. Period change requires two full windows and a positive earlier total. Amounts are rounded half-up to cents at presentation. Independently rounded rows may differ by a cent from displayed totals.
- The dashboard's average CPU is the mean of present latest readings. Historical charts and weekly summaries weight available samples equally. Time gaps and absent telemetry are not filled. Running or available describes provider control-plane state, not application readiness. For database services with elastic or special storage allocation, verify storage against the provider console.

## Decision rules

| Finding | Minimum evidence | Priority |
|---|---|---|
| Idle VM | Seven UTC days with CPU readings, sampled peak below 2% | High |
| Underutilized VM | Seven days, mean below 10%, peak below 30%, idle rule did not match | Medium |
| Possible oversizing | Seven CPU and memory days, mean CPU below 20%, peak CPU and memory below 40% | Medium |
| Unattached storage | EBS or managed disk with no reported attachment | High |
| Unused address | Elastic or Azure public IP with no recognized association | Medium |
| Cost increase | Last complete day at least the configured percentage over a positive mean of the previous seven complete days | High |
| Missing tags | Required value missing or empty, excluding unavailable S3 tag reads | Low |

CPU rules require a current observation and are mutually exclusive. Each priced finding uses positive attributable charges over the selection multiplied by 30 and divided by the selected day count. This gives a **hypothetical ceiling if every observed charge for that resource could be avoided**. It is not a realized saving. Partial attribution, commitments, reservations, egress and replacement costs can change outcomes. No price is assigned to downsizing, tagging or anomalies. Review dependencies, backups, standby requirements and service objectives with the owner.

Alerts use the latest CPU reading, state transitions and disappearance, current month spending against the threshold, and daily cost anomalies. A continuing high CPU or budget condition keeps its existing alert. A state transition is an event and resolves at the following evaluation. Marking a notification as read does not resolve it. SMTP delivery is retried for active, unmailed alerts. For guaranteed delivery across outages, use a durable notification queue and an idempotent delivery provider.
