# Cloud integration and operating costs

## Separate monitoring from provisioning

The default deployment is synthetic. Switching to live mode issues inventory, monitoring and billing queries. Get approval for the potential API charges first. Use a dedicated identity for each provider, a separate live database and a new Compose project per organization. Keep the selected cloud accounts and regions fixed for that database. A change of scope can make resources appear to disappear and mix billing history. Keep the demo identity away from real workloads.

The service reads metadata and metrics. It never reads objects, database rows from monitored RDS instances, VM disks or secret values. Azure Cost Management uses an HTTP POST for its read query. There are no mutation endpoints for cloud resources. CLI examples below are for operators who have approved live access.

### AWS

1. Enable Cost Explorer through your billing administrator. Attach [the inventory and billing policy](../ops/aws-read-only.json) to a dedicated role. Remove `ce:GetCostAndUsageWithResources` unless you opt into resource costs. Scope S3 location and tag reads to approved buckets where possible and review the account-wide list and describe actions. Use an account whose Cost Explorer billing view matches the resources being monitored. A management account can include member account charges.
2. Configure `LIVE_PROVIDERS=AWS` or `LIVE_PROVIDERS=AWS,Azure` and a comma-separated `AWS_REGIONS`. EC2, EBS, Elastic IPs and RDS are queried in those regions. General purpose S3 buckets are enumerated account-wide and their metrics queried in the bucket region. Cost Explorer uses us-east-1 and its billing scope spans regions.
3. Prefer a runtime role, or use a short-lived SDK session. A native install can use an existing named SDK profile with `AWS_PROFILE`. The optional live Compose overlay can consume temporary session environment variables. It does not mount your home directory. Replace expired credentials before the next run.
4. EC2 CPU and RDS CPU/free storage use the newest five-minute average in a 15-minute window. EC2 memory and disk percentages need [CloudWatch agent metrics](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/metrics-collected-by-CloudWatch-agent.html) under `CWAgent` with an InstanceId-only aggregate for `mem_used_percent` and `disk_used_percent`. Extra dimensions or another namespace produce no match. The AWS collector never installs agents. RDS storage uses allocated GiB minus free bytes where the allocation represents a fixed capacity. S3 uses daily [StandardStorage BucketSizeBytes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/metrics-dimensions.html) only. Other storage classes are excluded.
5. [GetCostAndUsage](https://docs.aws.amazon.com/aws-cost-management/latest/APIReference/API_GetCostAndUsage.html) provides daily unblended charges by service. For optional attribution, enable the relevant Cost Explorer resource data and set `AWS_RESOURCE_COSTS=true`. [GetCostAndUsageWithResources](https://docs.aws.amazon.com/aws-cost-management/latest/APIReference/API_GetCostAndUsageWithResources.html) is requested only for EC2 compute and the last 13 complete days. Mapped instance charges are deducted from the matching service amount. The residual stays unattributed. Missing permissions leave service totals intact. Earlier periods and non-EC2 services may have no resource-level prices.

### Microsoft Azure

1. Use a managed identity when available. Grant read access at the target subscription with Reader and [Cost Management Reader](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/management-and-governance#cost-management-reader). Verify billing visibility under the subscription agreement and restrict scope to the approved subscription. No Contributor, storage key listing, blob data access or VM run commands are required.
2. Set `AZURE_SUBSCRIPTION_ID` to the subscription UUID. Include `Azure` in `LIVE_PROVIDERS`. The collector calls public Azure Resource Manager using DefaultAzureCredential with interactive browser login disabled. A native development session can use an existing Azure CLI login. For local containers the overlay can also read tenant ID, client ID and a secret from a trusted runtime. Prefer federated or managed identity for persistent hosting.
3. The adapter enumerates resource groups, VM power states, storage accounts, managed disks and public IPs. It calls [Azure Monitor](https://learn.microsoft.com/en-us/rest/api/monitor/metrics/list?view=rest-monitor-2023-10-01) for [VM CPU and available memory percentage](https://learn.microsoft.com/en-us/azure/azure-monitor/reference/supported-metrics/microsoft-compute-virtualmachines-metrics). Memory usage is 100 minus available percent. Missing series remain blank. Storage accounts use [hourly UsedCapacity](https://learn.microsoft.com/en-us/azure/azure-monitor/reference/supported-metrics/microsoft-storage-storageaccounts-metrics) in bytes.
4. The [Cost Management Query API](https://learn.microsoft.com/en-us/rest/api/cost-management/query/usage?view=rest-cost-management-2025-03-01) requests daily actual pre-tax cost by service and resource ID at subscription scope. ARM IDs are normalized to lowercase. Provider-specific taxation, credits, discounts and amortization rules can differ across clouds. This dashboard is an operational summary, not an invoice reconciliation tool.

### Live startup after approval

Use a separate checkout or private environment file generated for the live project. For example, run `python scripts/configure.py` once in that checkout. Set `CLOUDPULSE_MODE=live`, the provider settings above, `MONTHLY_BUDGET_USD` and appropriate ports. Keep keys outside source control. The example overlay accepts credentials from the invoking environment. Environment variables can be inspected by a Docker administrator. Use an approved identity or secret delivery system before production use.

```sh
docker compose -p cloudpulse-live -f compose.yaml -f compose.live.yaml up --build -d --wait
```

Sign in with the bootstrap account. Check Settings for successful inventory and billing timestamps for each provider. Compare resource IDs, daily charges and CPU with the provider consoles using the same time range. Test partial coverage by removing a permission in an isolated test identity. Warnings should appear and prior data should remain available. Use Settings → Collect now for an explicit admin refresh. Each refresh can incur charges.

To enable email, set `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM` and a single approved `ALERT_EMAIL`. Add `SMTP_USER` and `SMTP_PASSWORD` if required. The relay must support STARTTLS. The application sends one digest of new active signals on a collection pass. Failed deliveries retry only while signals remain active. Demo mode never sends mail.

### Cost estimation

The local synthetic mode issues zero provider queries. Local compute, disk, networking and any hosting remain your responsibility. Estimate monthly live charges from the number of collection cycles, resource counts, pages, metric lookups, custom metrics, SMTP and infrastructure. With a 60-minute interval, a 30-day month has up to 720 scheduled intervals before retries, manual runs and collection duration.

- At [AWS Cost Explorer primary-view pricing](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/), one single-page query per hour for 30 days at $0.01 per request is **$7.20** for that API alone. An additional single-page resource query every hour adds $7.20 under the same assumptions. Pagination, custom views and resource-level features may add fees.
- For CloudWatch, budget approximately three metric queries per running EC2 instance, two per database and one per bucket per cycle, plus pagination and any agent publishing costs. Apply [current CloudWatch pricing](https://aws.amazon.com/cloudwatch/pricing/) for the selected regions and usage tiers. A batch can contain many metrics.
- For Azure, estimate one metrics call per VM and storage account per cycle plus inventory and billing pages. Verify [Azure Monitor pricing](https://azure.microsoft.com/en-us/pricing/details/monitor/) and the subscription agreement. Include any diagnostic ingestion and retention charges configured outside this application.
- Demonstration Terraform has no active modules by default. Opt-in storage may incur charges for operations, data, replication or egress. Use the [AWS calculator](https://calculator.aws/) and [Azure calculator](https://azure.microsoft.com/en-us/pricing/calculator/) with the proposed regions and actual usage before approval. No paid provision is required to demonstrate the platform.

## Optional infrastructure and cleanup

The roots `infra/aws` and `infra/azure` instantiate independent modules only with `enabled=true`. Use a separate provisioning identity with relevant write access. Never give the collector these privileges. Protect state and saved plans like credentials. Azure requires an authorized subscription through `ARM_SUBSCRIPTION_ID` and pre-registered resource providers. Choose a globally unique lowercase storage suffix.

```sh
terraform -chdir=infra/aws init
terraform -chdir=infra/aws plan -var=enabled=true -out=demo.tfplan
terraform -chdir=infra/azure init
terraform -chdir=infra/azure plan -var=enabled=true -var=suffix=youruniqueid -out=demo.tfplan
```

Review each saved plan and estimated cost separately. Only after explicit approval, apply the intended saved plan with `terraform -chdir=infra/aws apply demo.tfplan` or `terraform -chdir=infra/azure apply demo.tfplan`. The examples create a blocked-public-access S3 bucket or an Azure group with a Standard LRS storage account. Keep both empty. Monitoring does not require Terraform.

For cleanup, first verify the workspace, account, region, state and resource names. Review `terraform -chdir=infra/aws plan -destroy -var=enabled=true` or `terraform -chdir=infra/azure plan -destroy -var=enabled=true -var=suffix=youruniqueid` with the original values. Confirm no unrelated resources or user data are present, particularly in the Azure group. After deletion is approved, run the corresponding `terraform destroy` with the same directory and variables, review the prompt and verify that `terraform state list` is empty. Nonempty S3 buckets need separate data retention decisions. Never discard state before verifying cleanup. Remove test role assignments, revoke temporary sessions, check residual billing, and stop the live Compose stack with the same project and file arguments followed by `down`. See the README for local volume removal.
