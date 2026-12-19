# Verification record

## Local synthetic deployment

The following checks were run on Windows with Python 3.12, Node.js 24, Docker Desktop, PostgreSQL 16, Grafana 12.4.1 and Terraform 1.14.8. All workload data was generated locally. These are functional checks. No production performance or realized savings were measured.

| Check | Result | Scope |
|---|---|---|
| `python -m pytest -q` in backend | 16 passed | Accounting, missing dates, rule coverage, auth, role enforcement, provider adapters with mocks, pagination, stale snapshots, PDF and CSV, email deduplication |
| `ruff check backend` and `ruff format --check backend` | Passed | 16 Python files in application and tests |
| `npm --prefix frontend test` | 5 passed | Missing vs zero values, inventory filtering and drilldown, priority filter, spend navigation, notification IDs |
| `npm --prefix frontend run build` | Passed | TypeScript type check and Vite production assets |
| Compose configuration | Passed | Default and live overlay parsed with `config --quiet` |
| Compose startup | Passed using the local bundle target | API and PostgreSQL health checks, Grafana provisioned on local port 3301 |
| `python scripts/smoke.py` | Passed | 134 synthetic resources, 30 daily records, both provider scopes, matching totals, PDF and CSV responses, four report types, Grafana dashboard and datasource health |
| PostgreSQL grant check | Passed | Reader can select aggregate spend and cannot select users |
| Browser review | Passed | Desktop dark mode and phone-width light mode, responsive menu, deployed Azure filter, seven-day date range and managed disk evidence dialog |
| PDF review | Passed | Parsed all four scheduled report types with pypdf and visually checked both pages of the synthetic recommendation export after correcting fixture classification |
| Terraform | Passed | Recursive formatting check, provider initialization without a backend and validation of both roots using AWS 6.75.0 and AzureRM 4.81.0 |

## Reproduction and limitations

Run the commands in the [README](../README.md#tests-and-delivery-pipeline). Run the smoke script from the repository root with a running demo stack and the corresponding private configuration. The smoke test uses standard-library HTTP on loopback. The backend test run emitted a Starlette dependency deprecation warning for an AnyIO alias. An earlier frontend run timed out while the machine was under memory pressure. The final run used a 30-second per-test timeout. The normal Docker source build was interrupted during dependency setup to avoid repeating the frontend work on the constrained host. The deployed image contains the locally type-checked and compiled console. GitHub Actions is configured to exercise the default source build when pushed.

See [GitHub Actions](https://github.com/BhanuPartapSinghRana/CloudPulse/actions/workflows/ci.yml) for results by commit.

No cloud account credentials were used. AWS and Azure results are mocked, SMTP is mocked, and no external email was sent. No Terraform plan, apply or destroy was executed. Verify billing agreement compatibility, coverage, identity, quotas and network access in an approved environment. Validate the real SMTP relay with an approved recipient before relying on delivery. High availability, disaster recovery, load behavior and a production security review are outside these local results.
