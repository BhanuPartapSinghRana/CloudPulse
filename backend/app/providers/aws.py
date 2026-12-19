from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

import boto3
from botocore.config import Config

from . import Asset, Batch, Bill, percent, usd

COMPUTE = "Amazon Elastic Compute Cloud - Compute"


def tags(rows):
    return {item["Key"]: item.get("Value", "") for item in rows}


def pages(client, operation, key, **kwargs):
    for page in client.get_paginator(operation).paginate(**kwargs):
        yield from page.get(key, [])


def billing(client, start, end, details, batch):
    def query(first, resource=False):
        params = dict(
            TimePeriod={"Start": first.isoformat(), "End": end.isoformat()},
            Granularity="DAILY",
            Metrics=["UnblendedCost"],
            GroupBy=[{"Type": "DIMENSION", "Key": "RESOURCE_ID" if resource else "SERVICE"}],
        )
        if resource:
            params["Filter"] = {"Dimensions": {"Key": "SERVICE", "Values": [COMPUTE]}}
        method = client.get_cost_and_usage_with_resources if resource else client.get_cost_and_usage
        while True:
            result = method(**params)
            for period in result["ResultsByTime"]:
                for group in period["Groups"]:
                    charge = group["Metrics"]["UnblendedCost"]
                    yield (
                        date.fromisoformat(period["TimePeriod"]["Start"]),
                        group["Keys"][0],
                        usd(charge["Amount"], charge["Unit"]),
                        period.get("Estimated", False),
                    )
            if not result.get("NextPageToken"):
                break
            params["NextPageToken"] = result["NextPageToken"]

    totals = defaultdict(Decimal)
    flags = {}
    for day, service, value, flag in query(start):
        totals[day, service] += value
        flags[day, service] = flag
    bills = []
    if details:
        try:
            lines = list(query(max(start, end - timedelta(days=13)), True))
            for day, rid, value, flag in lines:
                if rid.startswith("i-") and (day, COMPUTE) in totals:
                    totals[day, COMPUTE] -= value
                    bills.append(Bill(day, COMPUTE, rid, value, flag))
        except Exception:
            batch.warn("EC2 resource billing unavailable. Showing service totals only.")
    bills.extend(
        Bill(day, service, "", value, flags[day, service])
        for (day, service), value in totals.items()
        if value
    )
    return bills


def metrics(client, specs, at, batch):
    """Batch CloudWatch reads by period, keeping only the most recent timestamp."""
    for period, items in specs.items():
        for offset in range(0, len(items), 300):
            chunk = items[offset : offset + 300]
            queries = []
            for n, (_, _, namespace, metric, dimensions, _) in enumerate(chunk):
                queries.append(
                    {
                        "Id": f"m{n}",
                        "MetricStat": {
                            "Period": period,
                            "Stat": "Average",
                            "Metric": {
                                "Namespace": namespace,
                                "MetricName": metric,
                                "Dimensions": [
                                    {"Name": k, "Value": v} for k, v in dimensions.items()
                                ],
                            },
                        },
                    }
                )
            try:
                params = dict(
                    MetricDataQueries=queries,
                    StartTime=at - timedelta(seconds=period * 3),
                    EndTime=at,
                    ScanBy="TimestampDescending",
                )
                seen = set()
                while True:
                    data = client.get_metric_data(**params)
                    for row in data["MetricDataResults"]:
                        if row["Id"] in seen or not row["Values"]:
                            continue
                        seen.add(row["Id"])
                        item, field, *_, transform = chunk[int(row["Id"][1:])]
                        setattr(item, field, transform(row["Values"][0]))
                    if not data.get("NextToken"):
                        break
                    params["NextToken"] = data["NextToken"]
            except Exception:
                batch.warn("CloudWatch returned incomplete metrics.")


def collect(cfg, at, start, session=None):
    session = session or boto3.Session()

    def client(service, region):
        return session.client(
            service,
            region_name=region,
            config=Config(connect_timeout=5, read_timeout=25, retries={"max_attempts": 3}),
        )

    batch = Batch()
    queries = defaultdict(lambda: defaultdict(list))
    for region in cfg.regions:
        ec2 = client("ec2", region)
        for reservation in pages(ec2, "describe_instances", "Reservations"):
            for vm in reservation["Instances"]:
                state = vm["State"]["Name"]
                if state == "terminated":
                    continue
                rid = vm["InstanceId"]
                labels = tags(vm.get("Tags", []))
                item = Asset(
                    rid,
                    labels.get("Name", rid),
                    "EC2",
                    region,
                    "Healthy" if state == "running" else state.title(),
                    labels,
                    vm["InstanceType"],
                )
                batch.assets.append(item)
                if state == "running":
                    for field, ns, metric in [
                        ("cpu", "AWS/EC2", "CPUUtilization"),
                        ("memory", "CWAgent", "mem_used_percent"),
                        ("storage", "CWAgent", "disk_used_percent"),
                    ]:
                        queries[region][300].append(
                            (item, field, ns, metric, {"InstanceId": rid}, percent)
                        )
        for volume in pages(ec2, "describe_volumes", "Volumes"):
            rid = volume["VolumeId"]
            labels = tags(volume.get("Tags", []))
            free = volume["State"] == "available" and not volume.get("Attachments")
            batch.assets.append(
                Asset(
                    rid,
                    labels.get("Name", rid),
                    "EBS",
                    region,
                    "Unattached" if free else volume["State"].title(),
                    labels,
                    f"{volume['Size']} GiB",
                    not free,
                )
            )
        for ip in ec2.describe_addresses()["Addresses"]:
            rid = ip.get("AllocationId", ip["PublicIp"])
            busy = bool(
                ip.get("AssociationId") or ip.get("NetworkInterfaceId") or ip.get("InstanceId")
            )
            batch.assets.append(
                Asset(
                    rid,
                    ip["PublicIp"],
                    "Elastic IP",
                    region,
                    "Healthy" if busy else "Unattached",
                    tags(ip.get("Tags", [])),
                    attached=busy,
                )
            )
        for db in pages(client("rds", region), "describe_db_instances", "DBInstances"):
            key = db["DBInstanceIdentifier"]
            state = db["DBInstanceStatus"]
            item = Asset(
                db["DBInstanceArn"],
                key,
                "RDS",
                region,
                "Healthy" if state == "available" else state.title(),
                tags(db.get("TagList", [])),
                db["DBInstanceClass"],
            )
            batch.assets.append(item)
            for field, metric, transform in [
                ("cpu", "CPUUtilization", percent),
                (
                    "storage",
                    "FreeStorageSpace",
                    lambda v, size=db.get("AllocatedStorage"): (
                        percent(100 - 100 * v / (size * 1024**3)) if size and size > 0 else None
                    ),
                ),
            ]:
                queries[region][300].append(
                    (
                        item,
                        field,
                        "AWS/RDS",
                        metric,
                        {"DBInstanceIdentifier": key},
                        transform,
                    )
                )
    s3 = client("s3", cfg.regions[0])
    for bucket in pages(s3, "list_buckets", "Buckets"):
        name = bucket["Name"]
        region = (
            bucket.get("BucketRegion")
            or s3.get_bucket_location(Bucket=name)["LocationConstraint"]
            or "us-east-1"
        )
        if region == "EU":
            region = "eu-west-1"
        regional = client("s3", region)
        try:
            labels = tags(regional.get_bucket_tagging(Bucket=name)["TagSet"])
        except Exception as exc:
            labels = {}
            if getattr(exc, "response", {}).get("Error", {}).get("Code") != "NoSuchTagSet":
                labels = {"__unavailable__": True}
                batch.warn("Some S3 tags are unavailable.")
        item = Asset(name, name, "S3", region, "Discovered", labels)
        batch.assets.append(item)
        queries[region][86400].append(
            (
                item,
                "bytes_used",
                "AWS/S3",
                "BucketSizeBytes",
                {"BucketName": name, "StorageType": "StandardStorage"},
                int,
            )
        )
    for region, specs in queries.items():
        metrics(client("cloudwatch", region), specs, at, batch)
    try:
        batch.bills = billing(client("ce", "us-east-1"), start, at.date(), cfg.aws_details, batch)
    except Exception:
        batch.warn(
            "Cost Explorer unavailable or currency unsupported. Check permissions and billing settings."
        )
    return batch
