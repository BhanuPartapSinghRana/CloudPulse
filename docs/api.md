# REST API

Open [Swagger UI](http://127.0.0.1:8080/docs), [ReDoc](http://127.0.0.1:8080/redoc) or the [OpenAPI schema](http://127.0.0.1:8080/openapi.json) on the running Compose service. Native development uses port 8000. Responses are JSON unless a download format is requested. The browser and API share an origin.

## Access

Send `X-CloudPulse: 1` on all POST requests. Swagger users can use an API client to add this header. Live requests require a valid `cp_session` cookie except health and login. Only the session token lives in an HttpOnly, SameSite Strict cookie. Set `SECURE_COOKIES=true` behind HTTPS. Login accepts a JSON body with `name` and `password`. An invalid login returns 401. Ten attempts in a rolling minute per client address trigger a 429 response on the next attempt. The limiter is process-local. Account password changes revoke prior sessions.

| Method | Route | Minimum role | Contract |
|---|---|---|---|
| GET | /api/health | Public | Database connectivity and mode. Does not guarantee provider freshness |
| POST | /api/login | Public | Establish an eight-hour session |
| POST | /api/logout | Public | Revoke the supplied session |
| GET | /api/me | Viewer | User, role, mode, enabled providers, policy and cadence |
| GET | /api/dashboard | Viewer | Filtered summary, series, breakdowns, budget, inventory, sync state and advisory evidence |
| GET | /api/alerts | Viewer | Up to 200 newest alerts including read and resolution status |
| POST | /api/alerts/read | Viewer | JSON array of up to 200 alert IDs, such as `[1,2]` |
| GET | /api/reports | Viewer | Newest 100 report metadata entries |
| GET | /api/reports/{id} | Analyst | Archived file with `format=csv` or `format=pdf` |
| GET | /api/export | Analyst | On-demand file with kind, format and dashboard filters |
| POST | /api/collect | Admin | Synchronous collection request. Review sync warnings in the next dashboard response |

The unauthenticated demo guest is an analyst with synthetic access. A signed-in viewer cannot export. Accounts are administered through the server CLI. All roles are read-only with respect to cloud assets.

### Dashboard scope

`provider` accepts `All`, `AWS` or `Azure`. Optional `start` and `end` are inclusive ISO dates, 1–90 complete UTC days within the last 180 days, defaulting to 30 days through yesterday. Export kinds are `Inventory`, `Costs`, `Weekly utilization` and `Recommendations`. On demand the utilization export uses the selected range.

```sh
curl --fail "http://127.0.0.1:8080/api/dashboard?provider=Azure"
curl --fail "http://127.0.0.1:8080/api/export?provider=AWS&kind=Costs&format=csv" -o aws-costs.csv
```

| Dashboard section | Meaning |
|---|---|
| mode, sync | Source and per-cloud collection and billing timestamps with safe warnings |
| series | UTC day, provider charges, total, CPU and spending on priced candidates |
| total, change, billingDays, estimated | USD total, percent change, common billing coverage and provider estimate flag |
| providers, services, monthly, breakdown | Alternate aggregations of the same charges. Do not add across aggregations |
| inventory | Current observations with provider ID, tags, state, percentages, used bytes, period price and mean/peak CPU |
| advice, savings | Evidence, priority and optional 30-day ceiling. Missing estimates are null |
| budget | Current UTC month across providers, spent, limit, threshold, billing days and forecast |

Errors use an HTTP status and `detail`. Missing authentication yields 401, insufficient rights or missing POST header 403, unknown report 404, overlapping collection 409 and invalid parameters 422. Network and provider failures can yield partial data with sync warnings. A healthy API returning stale data must be investigated. Verify both timestamps and coverage before acting.
