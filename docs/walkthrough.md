# Demonstration and interview guide

## Five-minute tour

1. Open the [console](http://127.0.0.1:8080). Verify the **Demo · Synthetic data** badge. All names, observations and charges are generated locally. Date-dependent results will vary. The fixture contains 80 AWS records and 54 Azure records including resource groups.
2. Select AWS, then Azure, then All providers. Compare the provider totals in Cost analytics with the combined amount. Choose seven or thirty complete UTC days. Toggle the trend legends, hover a point and switch to weekly buckets. The right chart shows positive charges by service. The table includes credits.
3. Open Resources. Sort by highest CPU and select an instance. Compare the current reading to the historical mean and peak. Use Ctrl+K to search by service or ID. Filter by region in the inventory search box. Open a storage asset. A dash indicates unavailable data.
4. Open Optimization. Inspect a high-priority idle VM and its evidence, then filter to low-priority missing tags. The idle scenario assumes all observed charges could be avoided. Tag compliance does not have a dollar estimate. There is no cloud mutation button.
5. Open the notification bell, mark a signal read and verify the unread count. Compare the monthly budget and projection with the current month. A forecast may be unavailable early in the month.
6. Open Reports and download a synthetic PDF or CSV. Export a provider-scoped cost report from the dashboard and compare the totals. Switch themes. Open Settings for the collection policy and documentation link.

## Interview narrative

**What problem does the product solve?** Operators have to connect cloud health, utilization and spend across consoles with different resource identifiers and billing semantics. CloudPulse keeps source identity, collection time and cost coverage visible alongside the measurements.

**Why separate inventory, samples and charges?** A current inventory is quick to query. Samples preserve changes and support time windows. A daily fact table avoids repeating an invoice amount for every metric. Joining by provider plus native resource ID prevents name collisions. A charge with no reliable ID stays unattributed.

**How do you avoid double counting?** AWS service totals are authoritative. When EC2 detail is enabled, the collector subtracts linked resource lines from the service remainder. Azure returns a daily grouping by resource and service. Alternative breakdowns are independent views of the same facts.

**How do you defend a savings estimate?** Show the sample dates, mean, peak, reported attachment state and attributable cost. Explain that a 30-day extrapolation is conditional. Request owner review and validate commitments, recovery objectives and replacement pricing. Never describe synthetic results as observed savings.

**What happens during an outage?** An inventory failure leaves the last provider snapshot available. A failed metric can remain unknown. An unavailable billing API leaves prior charges in place. Check freshness and coverage independently. New active alerts can be delivered by SMTP. A failed message retries on the next pass if the condition remains active.

**How would you scale this design?** Begin with one scheduler, a relational store and a single API process. Separate the scheduler before scaling web replicas. Use a leased job per account and provider, bounded workers, a durable queue, retry backoff, provider quotas, time partitions, a report object store and a per-account watermark. Introduce tenant-scoped keys and authorization before accepting unrelated organizations. Benchmark with representative data before making performance claims.

**What would block production rollout?** Validate real permissions and billing reconciliation in an approved sandbox. Add TLS, enterprise identity federation and MFA at ingress, secret rotation, migrations, audit trails, backups, retention enforcement, recovery tests, data residency review and operating objectives. The provided local deployment does not implement high availability or multi-tenant isolation.
