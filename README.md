<h1 id="-cloudpulse"><img src="docs/cloudpulse-banner.webp" alt="CloudPulse — Multi-cloud monitoring and FinOps for AWS and Microsoft Azure"></h1>

[![CloudPulse checks on main](https://github.com/BhanuPartapSinghRana/CloudPulse/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/BhanuPartapSinghRana/CloudPulse/actions/workflows/ci.yml?query=branch%3Amain)

**CloudPulse is a read-only monitoring and FinOps dashboard for AWS and Microsoft Azure.** Compare spending, investigate resource health and review the evidence behind each optimization recommendation.

[Run the local demo](#quick-start) · [Explore the architecture](#architecture) · [Read the API reference](docs/api.md)

[![AWS](docs/badges/aws.svg)](docs/cloud-integration.md#aws)
[![Microsoft Azure](docs/badges/azure.svg)](docs/cloud-integration.md#microsoft-azure)
[![Python](docs/badges/python.svg)](backend/requirements.txt)
[![FastAPI](docs/badges/fastapi.svg)](docs/api.md)
[![React](docs/badges/react.svg)](frontend/src/main.tsx)
[![TypeScript](docs/badges/typescript.svg)](frontend/tsconfig.json)<br>
[![PostgreSQL](docs/badges/postgresql.svg)](docs/schema.md)
[![Docker](docs/badges/docker.svg)](compose.yaml)
[![Terraform](docs/badges/terraform.svg)](docs/cloud-integration.md#optional-infrastructure-and-cleanup)
[![Grafana](docs/badges/grafana.svg)](ops/dashboards/cloudpulse.json)
[![GitHub Actions](docs/badges/github-actions.svg)](.github/workflows/ci.yml)

## Table of Contents

| Topic | Jump to |
|---|---|
| **Product** | [CloudPulse](#-cloudpulse) · [Dashboard](#dashboard) · [Key Features](#key-features) · [Roadmap](#roadmap) |
| **Screenshots** | [Overview](#dashboard-overview) · [Cost analytics](#cost-analytics) · [Resource inventory](#resource-inventory) · [Optimization](#optimization) |
| **Getting started** | [Quick Start](#quick-start) · [What to Try](#what-to-try) · [Native Development without Docker](#native-development-without-docker) |
| **Design** | [Architecture](#architecture) · [Data Flow](#data-flow) · [Technology Stack](#technology-stack) · [Project Structure](#project-structure) |
| **Administration** | [Roles and Administration](#roles-and-administration) · [Configuration](#configuration) · [Reports and Coverage](#reports-and-coverage) |
| **Delivery** | [Tests and Delivery Pipeline](#tests-and-delivery-pipeline) · [Troubleshooting and Cleanup](#troubleshooting-and-cleanup) · [Deployment Boundary](#deployment-boundary) |
| **Guides** | [Cloud setup and costs](docs/cloud-integration.md) · [API reference](docs/api.md) · [Demo and interview guide](docs/walkthrough.md) · [Test results](docs/verification.md) |
| **Community** | [Contributing](#contributing) · [Acknowledgements](#acknowledgements) · [Author and Contact](#author-and-contact) · [License](#license) · [Footer](#footer) |

## Dashboard

This 23-second tour and all screenshots use **synthetic demo data**. Compare daily AWS and Azure spending, explore costs by service, then inspect the evidence behind an idle VM recommendation.

![CloudPulse demo comparing AWS and Azure costs, highlighting EC2 and Virtual Machines spending, and reviewing CPU history and a savings estimate for an idle EC2 instance](docs/screenshots/cloudpulse-demo.gif)

<details id="dashboard-overview">
<summary><strong>Overview</strong> · View a still image of the dashboard</summary>

The overview shows 30 days of spending alongside resource health and optimization findings. Savings estimates represent a 30-day upper bound.

![CloudPulse in dark mode showing daily AWS and Azure costs, spending by service, CPU usage and optimization findings](docs/screenshots/overview.png)

</details>

<details id="cost-analytics">
<summary><strong>Cost analytics</strong> · Compare weekly spending and check the month-end forecast</summary>

The 90-day view groups charges by week and breaks down totals by month. The budget panel tracks the current month across both providers.

![Light-mode cost analytics with weekly AWS and Azure trends, service shares, monthly totals and a forecast above the demo budget](docs/screenshots/cost-analytics.png)

</details>

<details id="resource-inventory">
<summary><strong>Resource inventory</strong> · Investigate high CPU usage across clouds</summary>

Filter by `api-gateway` and sort by CPU usage to see which AWS and Azure instances need attention. Each row also shows the region, health, memory usage and cost for the selected period.

![CloudPulse inventory filtered to api-gateway, with an EC2 instance and an Azure virtual machine above 90 percent CPU](docs/screenshots/resources.png)

</details>

<details id="optimization">
<summary><strong>Optimization</strong> · Review high-priority recommendations</summary>

Open a finding to inspect the evidence behind it. A dash in the savings column means CloudPulse has no estimate for that finding.

![High-priority findings for idle virtual machines, unattached storage and an unexpected increase in AWS spending](docs/screenshots/optimization.png)

</details>

## Key Features

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="docs/screenshots/resources.png" title="View the resource inventory screenshot"><img src="docs/features/inventory.svg" width="36" height="36" alt="View the resource inventory screenshot"></a><br>
      <strong>Cloud inventory</strong><br>
      Search AWS and Azure resources by name, ID or region. Filter by service and health.
    </td>
    <td width="50%" align="center" valign="top">
      <a href="docs/screenshots/overview.png" title="View the utilization dashboard screenshot"><img src="docs/features/utilization.svg" width="36" height="36" alt="View the utilization dashboard screenshot"></a><br>
      <strong>Resource utilization</strong><br>
      Compare current CPU usage with its average and peak. Check memory and storage where available.
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="docs/screenshots/cost-analytics.png" title="View the cost analytics screenshot"><img src="docs/features/costs.svg" width="36" height="36" alt="View the cost analytics screenshot"></a><br>
      <strong>Cost analytics</strong><br>
      Break down costs by cloud, service or resource. Compare the month-end forecast with your budget.
    </td>
    <td width="50%" align="center" valign="top">
      <a href="docs/screenshots/optimization.png" title="View sample optimization findings"><img src="docs/features/optimization.svg" width="36" height="36" alt="View sample optimization findings"></a><br>
      <strong>Optimization</strong><br>
      Review idle VMs and unattached disks. Check the evidence and any estimated savings before acting.
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="#configuration" title="See alert thresholds and email settings"><img src="docs/features/alerts.svg" width="36" height="36" alt="See alert thresholds and email settings"></a><br>
      <strong>Alerts</strong><br>
      Track high CPU, status changes, budget thresholds and cost spikes. Enable email alerts in live mode.
    </td>
    <td width="50%" align="center" valign="top">
      <a href="#reports-and-coverage" title="See report schedules and coverage"><img src="docs/features/reports.svg" width="36" height="36" alt="See report schedules and coverage"></a><br>
      <strong>Scheduled reports</strong><br>
      Download inventory, utilization, cost and recommendation reports as PDF or CSV.
    </td>
  </tr>
</table>

[Five-minute demo](docs/walkthrough.md#five-minute-tour) · [Recommendation rules](docs/schema.md#decision-rules) · [Access by role](#roles-and-administration)

## Quick Start

The demo runs locally with **synthetic data**. It requires no AWS or Azure credentials and makes no cloud API or SMTP requests. All recommendations are advisory. The optional Terraform examples are disabled by default.

Use Docker with the Compose plugin and Python 3.12. Run the commands from the repository root. If you already have a `.env` file, confirm `CLOUDPULSE_MODE=demo` first. If `python` is unavailable, use `py -3.12` on Windows or `python3.12` on macOS and Linux.

```sh
python scripts/configure.py
docker compose up --build -d --wait
docker compose ps
python scripts/smoke.py
```

Open the [dashboard](http://127.0.0.1:8080) and look for **Demo · Synthetic data**. The smoke test checks inventory, billing totals, report downloads and Grafana’s connection to PostgreSQL.

| Service | Default address | Access |
|---|---|---|
| CloudPulse | [Dashboard](http://127.0.0.1:8080) | The demo opens as **Demo Analyst**. Sign in through the account menu to use another role. |
| API | [Swagger UI](http://127.0.0.1:8080/docs) · [Health](http://127.0.0.1:8080/api/health) | Health is public. Protected endpoints use the browser session in live mode. |
| Grafana | [Cloud operations](http://127.0.0.1:3000/d/cloudpulse) | Sign in as `admin` with `GRAFANA_PASSWORD` from the local `.env` file. |
| PostgreSQL | `db:5432` | Accessible only within the Compose network. |

**Credentials and ports**

- The [setup script](scripts/configure.py) creates a private `.env` from [the template](.env.example) and generates random passwords. Git ignores this file, and the script preserves it on subsequent runs. Use a separate checkout for each environment. Never share `.env` or resolved Compose output.
- CloudPulse uses `ADMIN_USER` and `ADMIN_PASSWORD` to create the initial administrator. Use the [account CLI](#roles-and-administration) to rotate a stored password. Changing `.env` alone cannot reset existing PostgreSQL or Grafana passwords. Keep `GRAFANA_PASSWORD` current for the smoke test.
- The dashboard and Grafana bind to loopback. To avoid a port conflict, set `CLOUDPULSE_PORT` or `GRAFANA_PORT` in `.env` before startup. For example, `GRAFANA_PORT=3301` moves [Grafana to port 3301](http://127.0.0.1:3301/d/cloudpulse).

<details>
<summary><strong>Optional build for low-memory machines</strong></summary>

After running the setup script, use Node.js 24 to build the dashboard on the host. This keeps TypeScript compilation separate from the Docker build. Use a fresh build from trusted source.

**Windows PowerShell**

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
$env:BUILD_TARGET = "local"
docker compose up --build -d --wait
Remove-Item Env:BUILD_TARGET
```

**macOS and Linux**

```sh
npm --prefix frontend ci
npm --prefix frontend run build
BUILD_TARGET=local docker compose up --build -d --wait
```

Run `python scripts/smoke.py` once the stack is ready. The default `standard` target builds the dashboard inside Docker.

</details>

## What to Try

1. In **Overview**, choose a provider and a period. Toggle either trend line or switch between daily and weekly buckets.
2. In **Resources**, sort by CPU or cost and inspect an asset. Compare current measurements with the sampled mean and peak. Press <kbd>Ctrl</kbd>+<kbd>K</kbd> or <kbd>⌘</kbd>+<kbd>K</kbd> to search.
3. In **Cost analytics**, compare providers, services, resources and months. The budget covers the current UTC month across providers. A forecast appears once all enabled providers have reported charges for every complete day of the month.
4. Open a finding in **Optimization**. A dash means no savings estimate is available. The 30-day ceiling assumes you could avoid all attributable charges. Review the evidence with the resource owner before acting.
5. Open **Alerts** to mark notifications read. View **Reports** for scheduled snapshots or use **Export** for the current selection. Test light and dark themes and responsive navigation.
6. In **Settings**, review connection timestamps, thresholds and tag requirements. Only administrators can use **Collect now**. The refresh icon reloads stored data without calling billing APIs.

[Step-by-step walkthrough and interview talking points](docs/walkthrough.md)

[↑ Back to contents](#table-of-contents)

## Architecture

In live mode, CloudPulse reads from an AWS account, an Azure subscription or both. Cloud credentials stay in the backend. The arrows show how data moves between cloud services, the Docker Compose stack and its clients.

![AWS and Azure services supply data to FastAPI. The React console uses the API, PostgreSQL exposes read-only views to Grafana, and live alerts can go to an email relay.](docs/diagrams/cloud-architecture.svg)

### Data Flow

The scheduler or an administrator starts collection. CloudPulse commits each provider's data separately, so a failed AWS read can leave the previous AWS snapshot in place while Azure updates. Refreshing the dashboard queries stored data without making another cloud API call.

![CloudPulse normalizes inventory and metrics into UTC samples, groups daily USD charges, and stores them in PostgreSQL for dashboard analysis, scheduled reports and alerts.](docs/diagrams/data-flow.svg)

Both diagrams use [AWS Architecture Icons](https://aws.amazon.com/architecture/icons/) and [Microsoft Azure Architecture Icons](https://learn.microsoft.com/en-us/azure/architecture/icons/).

## Technology Stack

| Component | Implementation |
|---|---|
| Dashboard | React, TypeScript, Recharts, Lucide, locally bundled Inter and Vite on Node.js 24 |
| Application | Python 3.12, FastAPI, SQLAlchemy, Argon2, opaque sessions, role checks and ReportLab |
| AWS inventory | Boto3 for EC2, EBS, Elastic IPs, S3 and RDS |
| Azure inventory | Azure Identity and Azure Resource Manager REST APIs for VMs, disks, public IPs, storage accounts and resource groups |
| Metrics | [![Amazon CloudWatch](docs/badges/cloudwatch.svg)](backend/app/providers/aws.py) [![Azure Monitor](docs/badges/azure-monitor.svg)](backend/app/providers/azure.py) |
| Billing | [![AWS Cost Explorer](docs/badges/cost-explorer.svg)](backend/app/providers/aws.py) [![Azure Cost Management](docs/badges/cost-management.svg)](backend/app/providers/azure.py) |
| Data | PostgreSQL 16 in Compose, optional SQLite for native development |
| Operations | Docker Compose, Grafana provisioning, opt-in Terraform, GitHub Actions |

Read the [architecture plan and data flow](docs/architecture.md), [schema and decision rules](docs/schema.md) and [API reference](docs/api.md).

## Project Structure

The [Dockerfile](Dockerfile) packages the React dashboard and FastAPI service in one image. [Docker Compose](compose.yaml) runs it alongside PostgreSQL and Grafana. The [Terraform examples](docs/cloud-integration.md#optional-infrastructure-and-cleanup) are separate and disabled by default.

```text
CloudPulse/
├── .github/              # Repository automation
│   └── workflows/        # GitHub Actions checks
├── backend/              # Python service and dependencies
│   ├── app/              # FastAPI routes, collection and FinOps rules
│   │   └── providers/    # AWS, Azure and synthetic data sources
│   └── tests/            # API, billing, alert and provider tests
├── docs/                 # Setup guides, API reference and walkthrough
│   ├── badges/           # Technology badges and attribution
│   ├── diagrams/         # Architecture and data flow diagrams
│   ├── features/         # Feature icons and their license
│   └── screenshots/      # Dashboard screenshots and demo GIF
├── frontend/             # React, TypeScript and Vite configuration
│   ├── public/           # Static assets served by the console
│   └── src/              # Pages, charts, API client and UI tests
├── infra/                # Optional Terraform examples
│   ├── aws/              # AWS configuration and provider lock file
│   ├── azure/            # Azure configuration and provider lock file
│   └── modules/          # Reusable Terraform modules
│       ├── aws/          # Private S3 bucket
│       └── azure/        # Resource group and storage account
├── ops/                  # PostgreSQL setup and AWS read-only policy
│   ├── dashboards/       # Grafana dashboard definitions
│   └── provisioning/     # Grafana startup configuration
│       ├── dashboards/   # Dashboard file locations
│       └── datasources/  # PostgreSQL connection for Grafana
├── scripts/              # Local setup, smoke tests and packaging
├── .env.example          # Environment variable template
├── compose.yaml          # Local API, PostgreSQL and Grafana stack
├── compose.live.yaml     # Optional live-mode overlay
├── Dockerfile            # API image with the compiled dashboard
└── LICENSE               # MIT license for CloudPulse
```

| Task | Where to start |
|---|---|
| Trace a dashboard request | Follow the [React API client](frontend/src/data.ts) to the [FastAPI routes](backend/app/main.py) and [cost calculations](backend/app/analytics.py). |
| Check how resources are collected | Start with the [collector](backend/app/collector.py), then open the [AWS](backend/app/providers/aws.py), [Azure](backend/app/providers/azure.py) or [demo](backend/app/providers/demo.py) provider. |
| Change a dashboard view | Open the [navigation and page layout](frontend/src/main.tsx), [resource and cost views](frontend/src/pages.tsx) or [charts](frontend/src/charts.tsx). |
| Reproduce a CI check | Find the command in the [workflow](.github/workflows/ci.yml) or inspect the [Compose smoke test](scripts/smoke.py). |

[↑ Back to contents](#table-of-contents)

## Native Development without Docker

Use Python 3.12 and Node.js 24. Start at the repository root and choose the commands for your operating system. The API loads the project’s `.env` if present. For a local demo, keep `CLOUDPULSE_MODE=demo` (the default) and leave `DATABASE_URL` unset in both the environment and `.env`.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**macOS and Linux**

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend ci
npm --prefix frontend run build
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open the [native dashboard](http://127.0.0.1:8000). The API serves the compiled UI and stores demo data in `backend/cloudpulse.db` using SQLite.

- **Hot reload** — Keep the API running. From the repository root in a second terminal, run `npm --prefix frontend run dev` (use `npm.cmd` in PowerShell). Open the URL that Vite prints. Vite proxies `/api` to port 8000.
- **PostgreSQL** — To replace SQLite, set `DATABASE_URL` to a `postgresql+psycopg://` connection string through the environment or a secret manager. Enable `GRAFANA_VIEWS` only after installing the schema and grants from [init.sql](ops/init.sql).

## Roles and Administration

| Permission | Viewer | Analyst | Admin |
|---|---|---|---|
| View dashboard, inventory, findings and report index | Yes | Yes | Yes |
| Mark personal alerts read | Yes | Yes | Yes |
| Download PDF and CSV | No | Yes | Yes |
| Request collection | No | No | Yes |
| Modify monitored cloud resources | No | No | No |

To create or update an account, replace `alice` with the username and choose `viewer`, `analyst` or `admin`. The CLI prompts for a password of at least 14 characters and revokes the user’s existing sessions.

| Environment | Command |
|---|---|
| Docker Compose, from the repository root | `docker compose exec api python -m app.auth alice viewer` |
| Native PowerShell, from `backend/` | `..\.venv\Scripts\python.exe -m app.auth alice viewer` |
| Native macOS or Linux, from `backend/` with the virtual environment active | `python -m app.auth alice viewer` |

## Configuration

Start with the [environment template](.env.example). The API reads these settings at startup.

| Setting | Default and behavior |
|---|---|
| `CLOUDPULSE_MODE` | Defaults to `demo`. Set `live` only after configuring read-only access. |
| `LIVE_PROVIDERS` | Empty by default. In live mode, use `AWS`, `Azure` or `AWS,Azure`. |
| `AWS_REGIONS` | Defaults to `us-east-1`. Separate multiple regions with commas. |
| `AWS_RESOURCE_COSTS` | Defaults to `false`. Enables optional EC2 billing detail when set to `true`. |
| `AZURE_SUBSCRIPTION_ID` | Required for live Azure collection. |
| `COLLECTION_MINUTES` | Defaults to 60 minutes, with a minimum of 5. Demo data changes once per UTC day. |
| `REQUIRED_TAGS` | Defaults to `Environment,Owner`. |
| `MONTHLY_BUDGET_USD` | Defaults to $16,000 in the synthetic demo. Live mode has no budget until configured. |
| `CPU_THRESHOLD` | High CPU alert threshold, 85% by default. |
| `BUDGET_THRESHOLD` | Budget alert threshold, 80% of the monthly limit by default. |
| `COST_INCREASE_PERCENT` | Defaults to a 30% increase over the previous seven days’ average. |
| `SECURE_COOKIES` | Defaults to `false` for local HTTP. Set to `true` when serving over HTTPS. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `ALERT_EMAIL` | Live email requires a STARTTLS relay and one recipient. The port defaults to 587. Set `SMTP_USER` and `SMTP_PASSWORD` if the relay requires authentication. |

See the [cloud integration guide](docs/cloud-integration.md) for permissions, [cost estimates](docs/cloud-integration.md#cost-estimation), live deployment and optional infrastructure. Even read-only API queries can incur charges. Obtain approval before connecting live accounts or provisioning resources.

## Reports and Coverage

Open **Reports** to download snapshots across all configured providers. CloudPulse generates them during collection using UTC dates. Use **Export** to create a PDF or CSV for the current selection.

| Scheduled report | When generated | Coverage |
|---|---|---|
| Daily infrastructure | Daily | Current inventory and the previous day’s charges |
| Recommendations | Daily | Current findings with evidence from the last 30 complete days |
| Weekly utilization | On first collection and each Monday | Mean and peak CPU over the last seven complete days |
| Monthly cost | Once per month when billing data is available | Previous calendar month, with at least one day of billing data shared by all enabled providers |

A snapshot preserves the data available at generation time. Late charges can change a later export. The date filter applies to costs and sampled metrics, while inventory reflects the latest collection. Missing observations remain unknown. Before comparing providers, check billing coverage and how each provider calculates USD charges.

[↑ Back to contents](#table-of-contents)

## Tests and Delivery Pipeline

[GitHub Actions](.github/workflows/ci.yml) checks the backend, frontend, both Terraform configurations and the Docker Compose demo on every push and pull request. The workflow has read-only repository permissions. It uses mocked cloud responses and never deploys cloud resources.

Run each group from the repository root. The backend and frontend commands assume you have installed the dependencies in [Native Development without Docker](#native-development-without-docker).

**Backend · Python 3.12**

Run these commands with the virtual environment active. In PowerShell, you can instead replace each `python` below with `..\.venv\Scripts\python.exe` after entering `backend`.

```sh
cd backend
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
cd ..
```

**Frontend · Node.js 24**

Use `npm.cmd` in PowerShell.

```sh
npm --prefix frontend test
npm --prefix frontend run build
```

**Infrastructure · Terraform 1.6 or later**

Initialization downloads the providers. These checks require no cloud credentials and create no infrastructure.

```sh
terraform fmt -check -recursive infra
terraform -chdir=infra/aws init -backend=false -input=false
terraform -chdir=infra/aws validate
terraform -chdir=infra/azure init -backend=false -input=false
terraform -chdir=infra/azure validate
```

**Compose demo**

Start the [demo stack](#quick-start), then run `python scripts/smoke.py`. See the [verification record](docs/verification.md) for test results and limitations.

## Troubleshooting and Cleanup

| Symptom | What to check |
|---|---|
| Missing data | Run `docker compose ps` and `docker compose logs --tail=60 api`. Check provider warnings, collection timestamps, permissions, metric dimensions and USD billing coverage. A healthy API can still have stale data. |
| Database startup fails | Check whether an existing volume expects different credentials. Restore the matching secret or ask a database administrator to rotate it. Keep the volume intact. |
| Grafana shows no series | Check API health, the selected time range, the PostgreSQL data source and the `observability.spend` and `observability.utilization` views. The Grafana reader can query only the views. |

**Stop and preserve data**

Run `docker compose down` to stop the local stack and `docker compose up -d --wait` to restart it. Reuse any `-p` and `-f` arguments from startup. Stop native servers with <kbd>Ctrl</kbd>+<kbd>C</kbd>.

> [!WARNING]
> **Permanent deletion.** Back up any data you need and verify the Compose project name first. Running `docker compose down --volumes --remove-orphans` deletes that project’s PostgreSQL and Grafana volumes.

**Retire a local installation**

- If you no longer need the default API image, remove it with `docker image rm cloudpulse-api`.
- After shutdown, remove only this project’s `.env`, `.venv`, `frontend/node_modules`, `frontend/dist` and `backend/cloudpulse.db` with its SQLite sidecar files, if present.
- Docker teardown leaves cloud resources in place. If you deployed any, keep the source and Terraform state until you finish the [infrastructure and identity cleanup](docs/cloud-integration.md#optional-infrastructure-and-cleanup) and verify that charges have stopped.

## Deployment Boundary

Use one database per organization with one fixed AWS account, one Azure subscription or one of each. Run a single API worker because the scheduler and collection lock run inside the API process. Separate scheduling before adding replicas.

Before handling production data, validate live access in an approved environment, test backup and restore procedures, and plan schema migrations. Add centralized audit logging, enterprise authentication, TLS, secret management, rate limits and data retention controls. Load-test the deployment for your workload. The demo provides no evidence of production performance or realized savings.

## Roadmap

This proposed roadmap prioritizes billing accuracy and team budgets. No release dates are set. Monitoring will remain read-only, and resource owners will decide whether to act on recommendations.

| Stage | Feature | What users could do |
|---|---|---|
| **Planned** | Billing reconciliation | Find gaps in each provider’s billing history and reload corrected charges without double counting. |
| **Planned** | Team budgets | Set budgets by owner or cost center using resource tags. See unallocated spend separately. |
| **Later** | Recommendation reviews | Assign findings to owners, record decisions and schedule follow-ups for deferred recommendations. |
| **Later** | Single sign-on and audit history | Map identity provider groups to [CloudPulse roles](#roles-and-administration). See who triggered a collection or exported a report. |
| **Exploring** | Multiple cloud accounts | Compare AWS accounts and Azure subscriptions with separate permissions and collection status for each. |
| **Exploring** | Forecast comparisons | Test the [current forecast](docs/schema.md#collection-and-calculations) and a model that accounts for weekday patterns against past monthly bills. |

See [Key Features](#key-features) for current capabilities and [verification results](docs/verification.md#reproduction-and-limitations) for test coverage and limitations.

## Contributing

Documentation fixes, regression tests and feature proposals are welcome. You can develop and test CloudPulse without AWS or Azure credentials.

**Report a bug or suggest a feature**

Search [GitHub Issues](https://github.com/BhanuPartapSinghRana/CloudPulse/issues) for related work before opening a new issue.

- For a **bug report**, include the commit or version, whether you used demo or live mode, steps to reproduce and the expected and actual results.
- For a **feature request**, describe the problem, who it affects and how the proposed change would help.

**Submit a pull request**

1. **Create a branch** from the latest `main` with a descriptive name such as `fix/forecast-coverage`. Use the [Docker demo](#quick-start) or [native setup](#native-development-without-docker).
2. **Keep the change focused.** Update the docs and tests for any behavior you change. Follow the [provider tests](backend/tests/test_providers.py) to mock cloud responses. For billing changes, test both expected totals and missing data.
3. **Run the relevant [local checks](#tests-and-delivery-pipeline).** If you changed the Compose stack, run `python scripts/smoke.py` against the running demo. Review `git diff --staged` before committing.
4. **Push your branch** and [open a pull request](https://github.com/BhanuPartapSinghRana/CloudPulse/compare) against `main`. Explain the change, link related issues and list your test results. Include demo screenshots for UI changes. Check the [GitHub Actions results](https://github.com/BhanuPartapSinghRana/CloudPulse/actions/workflows/ci.yml) after pushing.

> [!IMPORTANT]
> Keep monitoring read-only and recommendations advisory. Use synthetic data in tests and screenshots. Never share credentials, `.env` files, Terraform state or customer data in commits, issues or pull requests. Get approval before testing against live accounts or provisioning resources.

## Acknowledgements

Thank you to the maintainers, contributors and documentation teams behind the open-source projects and cloud services that CloudPulse uses.

| Area | How these projects support CloudPulse |
|---|---|
| **AWS** | [Boto3](https://github.com/boto/boto3) collects resource inventory, Amazon CloudWatch metrics and AWS Cost Explorer charges. |
| **Microsoft Azure** | [Azure Identity](https://github.com/Azure/azure-sdk-for-python/tree/main/sdk/identity/azure-identity) handles authentication. [Requests](https://github.com/psf/requests) calls the Azure Resource Manager, Azure Monitor and Azure Cost Management APIs. |
| **Python API** | [FastAPI](https://github.com/fastapi/fastapi) and Uvicorn serve the API. Pydantic validates inputs, argon2-cffi hashes passwords and python-dotenv loads local settings. |
| **Data and reports** | [SQLAlchemy](https://www.sqlalchemy.org/) and Psycopg connect the API to PostgreSQL. SQLite supports local development. [ReportLab](https://www.reportlab.com/) generates PDF reports. |
| **Dashboard** | [React](https://react.dev/) and TypeScript power the console. [Recharts](https://github.com/recharts/recharts) shows spending trends and costs by service. Vite builds the dashboard on Node.js. |
| **Operations** | [Docker Compose](https://github.com/docker/compose) runs the local stack. [Grafana](https://github.com/grafana/grafana) charts data from read-only PostgreSQL views. [Terraform](https://github.com/hashicorp/terraform) defines the optional AWS and Azure examples. |
| **Quality checks** | [GitHub Actions](.github/workflows/ci.yml) runs Ruff, pytest and Vitest. The tests use `httpx2` for API requests, pypdf for PDF exports, and React Testing Library with jsdom for dashboard interactions. |
| **Design** | [Lucide](https://lucide.dev/) supplies the interface icons. [Fontsource](https://fontsource.org/fonts/inter) packages Inter for local use. [Devicon](https://github.com/devicons/devicon) and the AWS and Azure architecture icon sets supply artwork for the README. |

[Backend dependencies](backend/requirements.txt) · [Python development tools](backend/requirements-dev.txt) · [Frontend dependencies](frontend/package.json) · [Artwork credits](docs/badges/README.md#icon-sources) · [Icon licenses](docs/features/LICENSE)

## Author and Contact

**Bhanu Partap Singh Rana** · Author and maintainer of CloudPulse

[GitHub (@BhanuPartapSinghRana)](https://github.com/BhanuPartapSinghRana) · [Connect on LinkedIn](https://www.linkedin.com/in/bhanu-partap-singh-rana-) · [Report a bug or request a feature](https://github.com/BhanuPartapSinghRana/CloudPulse/issues)

## License

CloudPulse is licensed under the [MIT License](LICENSE). Copyright © 2026 Bhanu Partap Singh Rana.

You may use, modify and distribute CloudPulse, including for commercial purposes. Retain the copyright and permission notices in all copies or substantial portions of the software. CloudPulse comes without warranty.

Third-party components and artwork retain their own terms. See the [badge and cloud icon credits](docs/badges/README.md#icon-sources) and the [Lucide and Feather license notices](docs/features/LICENSE).

---

<p id="footer" align="center">
  <img src="frontend/public/pulse.svg" width="44" height="38" alt="CloudPulse logo"><br>
  <strong>CloudPulse</strong> · Multi-cloud monitoring and FinOps
</p>

<p align="center">
  <a href="https://github.com/BhanuPartapSinghRana/CloudPulse"><strong>★ Star this repository</strong></a>
  &nbsp;·&nbsp; <a href="#table-of-contents">Table of Contents</a>
  &nbsp;·&nbsp; <a href="#-cloudpulse">↑ Back to Top</a>
</p>
