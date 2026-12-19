<h1 id="-cloudpulse"><img src="docs/cloudpulse-banner.webp" alt="CloudPulse — Multi-cloud monitoring and FinOps for AWS and Microsoft Azure"></h1>

[![CloudPulse checks on main](https://github.com/BhanuPartapSinghRana/CloudPulse/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/BhanuPartapSinghRana/CloudPulse/actions/workflows/ci.yml?query=branch%3Amain)

**A read-only AWS and Microsoft Azure monitoring and FinOps console.** CloudPulse combines inventory, resource utilization, billing, budgets and evidence-based optimization reviews in a single workspace.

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
| **Getting started** | [Quick start](#quick-start) · [What to try](#what-to-try) · [Native development without Docker](#native-development-without-docker) |
| **Design** | [Architecture](#architecture) · [Data flow](#data-flow) · [Technology stack](#technology-stack) · [Project Structure](#project-structure) |
| **Administration** | [Roles and administration](#roles-and-administration) · [Configuration](#configuration) · [Reports and coverage](#reports-and-coverage) |
| **Delivery** | [Tests and delivery pipeline](#tests-and-delivery-pipeline) · [Troubleshooting and cleanup](#troubleshooting-and-cleanup) · [Deployment boundary](#deployment-boundary) |
| **Guides** | [Cloud setup and costs](docs/cloud-integration.md) · [API reference](docs/api.md) · [Demo and interview guide](docs/walkthrough.md) · [Test results](docs/verification.md) |
| **Community** | [Contributing](#contributing) · [Acknowledgements](#acknowledgements) · [Author and Contact](#author-and-contact) · [License](#license) |

## Dashboard

This 23-second tour uses **synthetic demo data**. Compare daily AWS and Azure spending, explore costs by service, then inspect the evidence behind an idle VM recommendation.

![CloudPulse demo comparing AWS and Azure costs, highlighting EC2 and Virtual Machines spending, and reviewing CPU history and a savings estimate for an idle EC2 instance](docs/screenshots/cloudpulse-demo.gif)

<details id="dashboard-overview">
<summary><strong>Overview</strong> · View a still image of the dashboard</summary>

The overview shows 30 days of spending alongside resource health and optimization findings. All screenshots use synthetic data. Savings estimates represent a 30-day upper bound.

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
      Download daily inventory, weekly utilization and monthly cost reports as PDF or CSV.
    </td>
  </tr>
</table>

[Five-minute demo](docs/walkthrough.md#five-minute-tour) · [Recommendation rules](docs/schema.md#decision-rules) · [Access by role](#roles-and-administration)

## Quick start

The default demo needs no provider credentials and makes no cloud or SMTP requests. Recommendations are advisory. No monitoring code applies changes to cloud infrastructure. The separate Terraform examples are disabled by default.

Install Docker with the Compose plugin and Python 3.12 or newer. From this directory run the following commands. On Windows, use `python` or `py -3.12`.

```sh
python scripts/configure.py
docker compose up --build -d --wait
docker compose ps
```

The setup script writes randomized local credentials to a private, ignored `.env` file once. It preserves an existing file. Do not commit it, print its contents in CI, or share a resolved Compose configuration. Use a fresh checkout for each environment. The first build downloads dependencies and container images.

Run `python scripts/smoke.py` to verify the demo, including a Grafana datasource health check. The script uses the generated Grafana credential on loopback only. After rotating it, update your private environment accordingly. The table uses default ports. If port 3000 is occupied, set `GRAFANA_PORT=3301` in `.env` before startup and open the [alternate Grafana address](http://127.0.0.1:3301/d/cloudpulse).

| Service | Local address | Access |
|---|---|---|
| CloudPulse | [Dashboard](http://127.0.0.1:8080) | Guest analyst in demo. Use the account menu for administrator sign-in |
| API | [Swagger UI](http://127.0.0.1:8080/docs) · [Health](http://127.0.0.1:8080/api/health) | Same-origin session cookie in live mode |
| Grafana | [Cloud operations](http://127.0.0.1:3000/d/cloudpulse) | User `admin` and generated `GRAFANA_PASSWORD` in local `.env` |
| PostgreSQL | Internal address `db:5432` | Isolated Compose network. No host database port |

The admin name is `ADMIN_USER` and the bootstrap password is `ADMIN_PASSWORD` in `.env`. Rotate through the CLI. Changing the bootstrap environment value alone does not reset a stored password. PostgreSQL and Grafana initialization credentials also apply at first creation of their volumes. The default host bindings are loopback only. Set `CLOUDPULSE_PORT` and `GRAFANA_PORT` in `.env` if a port is occupied.

**Lower-memory Docker build** — Compile on the host first with Node.js 24. This avoids compiling TypeScript while Docker installs Python packages. Use only your own trusted, freshly built bundle.

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
$env:BUILD_TARGET = "local"
docker compose up -d --build --wait
Remove-Item Env:BUILD_TARGET
```

On Linux or macOS run the two npm commands using `npm`, then `BUILD_TARGET=local docker compose up -d --build --wait`. The default `standard` target builds both stages from source.

## What to try

1. In **Overview**, choose a provider and a period. Toggle either trend line or switch between daily and weekly buckets.
2. In **Resources**, sort by CPU or cost and inspect an asset. Compare current measurements with the sampled mean and peak. Use Ctrl+K to search.
3. In **Cost analytics**, compare providers, services, resources and months. The budget and forecast always refer to the current UTC month across providers.
4. Inspect **Optimization** evidence. A missing price remains blank. A savings ceiling assumes the observed charge could be avoided entirely. Verify all actions independently.
5. Open **Alerts** to mark notifications read. View **Reports** for scheduled snapshots or use **Export** for the current selection. Test light and dark themes and responsive navigation.
6. In **Settings**, review connection timestamps, thresholds and tag requirements. Only admins can initiate collection. The refresh icon reloads stored data without calling billing APIs.

[Step-by-step walkthrough and interview talking points](docs/walkthrough.md)

[↑ Back to contents](#table-of-contents)

## Architecture

In live mode, CloudPulse reads from an AWS account, an Azure subscription or both. Cloud credentials stay in the backend. The arrows show how data moves between cloud services, the Docker Compose stack and its clients.

![AWS and Azure services supply data to FastAPI. The React console uses the API, PostgreSQL exposes read-only views to Grafana, and live alerts can go to an email relay.](docs/diagrams/cloud-architecture.svg)

### Data flow

The scheduler or an administrator starts collection. CloudPulse commits each provider's data separately, so a failed AWS read can leave the previous AWS snapshot in place while Azure updates. Refreshing the dashboard queries stored data without making another cloud API call.

![CloudPulse normalizes inventory and metrics into UTC samples, groups daily USD charges, and stores them in PostgreSQL for dashboard analysis, scheduled reports and alerts.](docs/diagrams/data-flow.svg)

Both diagrams use [AWS Architecture Icons](https://aws.amazon.com/architecture/icons/) and [Microsoft Azure Architecture Icons](https://learn.microsoft.com/en-us/azure/architecture/icons/).

## Technology stack

| Component | Implementation |
|---|---|
| Dashboard | React, TypeScript, Recharts, Lucide and locally bundled Inter. Vite builds the console on Node.js 24. |
| Application | Python 3.12, FastAPI, SQLAlchemy, Argon2, opaque sessions, role checks and ReportLab |
| AWS inventory | boto3 for EC2, EBS, Elastic IPs, S3 and RDS |
| Azure inventory | Azure Identity and Azure Resource Manager REST APIs for VMs, disks, public IPs, storage accounts and resource groups |
| Metrics | [![Amazon CloudWatch](docs/badges/cloudwatch.svg)](backend/app/providers/aws.py) [![Azure Monitor](docs/badges/azure-monitor.svg)](backend/app/providers/azure.py) |
| Billing | [![AWS Cost Explorer](docs/badges/cost-explorer.svg)](backend/app/providers/aws.py) [![Azure Cost Management](docs/badges/cost-management.svg)](backend/app/providers/azure.py) |
| Data | PostgreSQL 16 in Compose, optional SQLite for native development |
| Operations | Docker Compose, Grafana provisioning, opt-in Terraform, GitHub Actions |

Read the [architecture plan and data flow](docs/architecture.md), [schema and decision rules](docs/schema.md) and [API reference](docs/api.md). One organization and one fixed account/subscription combination are supported per database. Keep one API worker because scheduling and the collection lock are in process.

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

## Native development without Docker

Use Python 3.12 and Node 24 for parity with the tested setup. The backend reads `.env` from the project when present. For a clean, synthetic run leave `CLOUDPULSE_MODE=demo` and `DATABASE_URL` unset. This path stores `backend/cloudpulse.db` and serves the production UI at [port 8000](http://127.0.0.1:8000) after a build.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend ci
npm --prefix frontend run build
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

For hot reload, leave the API running and start `npm --prefix frontend run dev` from the root in another terminal. Open the Vite URL. Its `/api` proxy targets port 8000. For a native PostgreSQL connection supply a `postgresql+psycopg://` SQLAlchemy URL through the environment or a secret manager. Leave `GRAFANA_VIEWS` off unless the observability schema and grants from [init.sql](ops/init.sql) are installed.

## Roles and administration

| Permission | Viewer | Analyst | Admin |
|---|---|---|---|
| View dashboard, inventory, findings and report index | Yes | Yes | Yes |
| Mark personal alerts read | Yes | Yes | Yes |
| Download PDF and CSV | No | Yes | Yes |
| Request collection | No | No | Yes |
| Modify monitored cloud resources | No | No | No |

Create or update a user in Compose using `docker compose exec api python -m app.auth alice viewer`. The CLI securely prompts for a password of at least 14 characters and revokes the user's existing sessions. Use `analyst` or `admin` as appropriate. In native development run `python -m app.auth alice viewer` from `backend` in the activated virtual environment.

## Configuration

| Setting | Default or meaning |
|---|---|
| CLOUDPULSE_MODE | `demo` or explicit `live` |
| LIVE_PROVIDERS | Empty until enabled. Comma-separated `AWS,Azure` in live mode |
| AWS_REGIONS / AWS_RESOURCE_COSTS | `us-east-1` / `false`. Optional EC2 billing detail |
| AZURE_SUBSCRIPTION_ID | Required for Azure live mode |
| COLLECTION_MINUTES | 60, minimum 5. The demo changes by UTC day |
| REQUIRED_TAGS | `Environment,Owner` |
| MONTHLY_BUDGET_USD | Generated fixture uses 16000. Live mode has no budget until configured |
| CPU_THRESHOLD / BUDGET_THRESHOLD / COST_INCREASE_PERCENT | 85 / 80 / 30 percent |
| SECURE_COOKIES | `false` for local HTTP. Enable with TLS |
| SMTP_HOST / SMTP_PORT / SMTP_FROM / ALERT_EMAIL | Live email relay and recipient. Optional SMTP_USER and SMTP_PASSWORD |

Use the [cloud integration guide](docs/cloud-integration.md) for scoped access, cost estimation, live deployment and optional infrastructure. No provider access is needed for tests. Query costs can accrue even for a read-only identity. Do not run Terraform or enable live mode without approval.

## Reports and coverage

Daily infrastructure and daily recommendation snapshots are generated on the first successful collection of the UTC day. The weekly report covers the prior seven complete days on Monday with an initial snapshot on first run. The monthly report covers the previous calendar month. Reports preserve data available when generated. Late billing revisions can make a new export differ. Inventory columns are current at generation. Absent provider observations stay null. The date filter controls billing and sampled metrics. A stakeholder should validate currency, visibility and billing basis before comparing providers.

[↑ Back to contents](#table-of-contents)

## Tests and delivery pipeline

```sh
cd backend
python -m pytest -q
ruff check .
ruff format --check .
cd ../frontend
npm test
npm run build
cd ..
terraform fmt -check -recursive infra
terraform -chdir=infra/aws init -backend=false
terraform -chdir=infra/aws validate
terraform -chdir=infra/azure init -backend=false
terraform -chdir=infra/azure validate
```

[GitHub Actions](.github/workflows/ci.yml) runs backend checks, frontend tests and build, Terraform validation and a demo Compose smoke test. It has read-only repository permissions and contains no cloud deployment step. [Local verification and limitations](docs/verification.md) distinguish executed tests from checks that need live credentials.

## Troubleshooting and cleanup

- **No data** — Check `docker compose ps` and `docker compose logs --tail=60 api`. Inspect provider warnings and timestamps. A healthy API can still have missing metrics. Verify scope, tag permission, agent dimensions and USD billing.
- **Database startup fails** — Check for an old volume with different initialization credentials. Restore the matching secret or rotate the database role using an authorized administrator. Never remove a volume to fix a credential mismatch.
- **Grafana shows no series** — Check API health, the time window, the CloudPulse datasource and the two observability views. The Grafana reader has no base-table privileges.
- **Stop and preserve data** — Run `docker compose down`. Restore with `docker compose up -d`. For a different project or overlay, pass the same `-p` and `-f` arguments used at startup. Stop native servers with Ctrl+C.
- **Permanent disposal** — After backing up any needed information and checking the project name, `docker compose down --volumes --remove-orphans` deletes that project's database and Grafana volumes. Remove the CloudPulse image with `docker image rm cloudpulse-api` only when no longer needed. Delete only this project's `.env`, `.venv`, `frontend/node_modules`, `frontend/dist` and native SQLite database and sidecars after shutdown if retiring the local project. Retain source files and Terraform state until infrastructure cleanup is verified.
- **Cloud cleanup** — Follow the [Terraform and identity cleanup steps](docs/cloud-integration.md#optional-infrastructure-and-cleanup). Verify no remaining charges. Docker teardown does not remove cloud resources.

## Deployment boundary

This repository provides a single-organization application and local deployment. Before handling production data, complete an approved live-provider validation, backups and restore exercises, schema migrations, centralized audit logging, enterprise authentication, TLS, secret delivery, rate limits, data retention and load testing. Separate scheduling before adding API replicas. No availability, benchmark or realized savings claims are made.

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
