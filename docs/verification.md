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

Run the commands in the [README](../README.md#tests-and-delivery-pipeline). Run the smoke script from the repository root with a running demo stack and the corresponding private configuration. The smoke test uses standard-library HTTP on loopback. After the FastAPI and test client update, all 16 backend tests passed locally with warnings treated as errors (`python -m pytest -W error -q`). An earlier frontend run timed out while the machine was under memory pressure. The final run used a 30-second per-test timeout. The local deployment used the compiled console. GitHub Actions exercises the default Docker source build on every push.

See [GitHub Actions](https://github.com/BhanuPartapSinghRana/CloudPulse/actions/workflows/ci.yml) for results by commit.

No cloud account credentials were used. AWS and Azure results are mocked, SMTP is mocked, and no external email was sent. No Terraform plan, apply or destroy was executed. Verify billing agreement compatibility, coverage, identity, quotas and network access in an approved environment. Validate the real SMTP relay with an approved recipient before relying on delivery. High availability, disaster recovery, load behavior and a production security review are outside these local results.

## Dependabot fix watch

The [hosted monitor](../.github/workflows/dependabot-watch.yml) checks [Dependabot #16738](https://github.com/dependabot/dependabot-core/issues/16738) and upstream release notes at minute 17 of each hour. The [tracking issue](https://github.com/BhanuPartapSinghRana/CloudPulse/issues/1) receives status updates and public links. Only the scheduled or manually started monitor on this repository’s main branch can post updates and request a fresh CI run. It uses GitHub’s temporary workflow token and requires no cloud accounts.

The monitor looks for a successful pip graph submission after a possible fix and checks job logs and annotations across active workflows. It checks the previous completed monitor run because the current log is still being written. A new clean graph can also reveal an unannounced rollout. A release alone cannot establish a clean result. GitHub controls when the managed graph job runs.

If a clean graph submission arrives long after a release, the monitor requires CI results from that submission time or later. It requests new checks when necessary, so it can inspect fresh logs even if earlier logs have expired.

### Automatic schedule renewal

GitHub can [disable scheduled workflows after 60 days of repository inactivity](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows). While the tracker is open and verification is pending, the monitor checks its own workflow timestamp each hour. On activation and every 28 days it calls GitHub’s [enable endpoint](https://docs.github.com/en/rest/actions/workflows#enable-a-workflow) for the active monitor only. It reads the workflow back and checks its ID, path, active state and new timestamp. This uses the existing temporary token with Actions write access. It creates no commits and needs no stored credentials.

The first renewal posts a confirmation on the tracker and exercises the CI dispatch path if checks are idle. This check cannot establish that Dependabot has shipped a fix. Later successful renewals appear in the Actions run summary and stay quiet on the tracker. A failed renewal raises an alert, leaves upstream checks running and is retried on subsequent hourly runs. Repeated renewal alerts are limited to one per calendar month.

Closing the tracker or completing verification stops renewals and further checks. The monitor respects manual disablement. Renewal depends on GitHub continuing to start scheduled runs. An already disabled workflow cannot start itself.

Run `python -m unittest discover -s scripts` from the repository root for the offline tests. With GitHub CLI authenticated, `python scripts/dependabot_watch.py` performs a read-only check.
