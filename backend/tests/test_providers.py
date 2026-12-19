from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import Mock

import pytest

from app.config import Settings
from app.providers import Batch, aws, azure, usd

NOW = datetime(2026, 3, 18)
DAY = NOW.date() - timedelta(days=1)


def result(key, value):
    return {
        "ResultsByTime": [
            {
                "TimePeriod": {"Start": str(DAY)},
                "Groups": [
                    {"Keys": [key], "Metrics": {"UnblendedCost": {"Amount": value, "Unit": "USD"}}}
                ],
            }
        ]
    }


def test_aws_paginated_reconciliation():
    ce = Mock()
    ce.get_cost_and_usage.side_effect = [
        {**result(aws.COMPUTE, "12.25"), "NextPageToken": "more"},
        result("S3", "7"),
    ]
    ce.get_cost_and_usage_with_resources.return_value = result("i-test", "10")
    lines = aws.billing(ce, DAY, NOW.date(), True, Batch())
    assert sum(line.amount for line in lines) == Decimal("19.25")
    assert lines[0].rid == "i-test"
    assert ce.get_cost_and_usage.call_args.kwargs["NextPageToken"] == "more"


def test_aws_inventory_and_missing_memory():
    session = Mock()
    client = session.client.return_value

    def paginator(op):
        fake = Mock()
        fake.paginate.return_value = [
            {
                "describe_instances": {
                    "Reservations": [
                        {
                            "Instances": [
                                {
                                    "InstanceId": "i-test",
                                    "State": {"Name": "running"},
                                    "InstanceType": "test",
                                }
                            ]
                        }
                    ]
                },
                "describe_volumes": {
                    "Volumes": [{"VolumeId": "disk", "State": "available", "Size": 10}]
                },
                "describe_db_instances": {
                    "DBInstances": [
                        {
                            "DBInstanceIdentifier": "db",
                            "DBInstanceStatus": "available",
                            "DBInstanceArn": "dbarn",
                            "DBInstanceClass": "db.test",
                            "AllocatedStorage": 10,
                        }
                    ]
                },
                "list_buckets": {"Buckets": [{"Name": "bucket", "BucketRegion": "us-east-1"}]},
            }[op]
        ]
        return fake

    client.get_paginator.side_effect = paginator
    client.describe_addresses.return_value = {"Addresses": [{"PublicIp": "192.0.2.1"}]}
    client.get_bucket_tagging.return_value = {"TagSet": []}
    client.get_metric_data.side_effect = [
        {
            "MetricDataResults": [
                {"Id": "m0", "Values": [44]},
                {"Id": "m4", "Values": [5 * 1024**3]},
            ]
        },
        {"MetricDataResults": [{"Id": "m0", "Values": [200]}]},
    ]
    client.get_cost_and_usage.return_value = result("S3", "2")
    batch = aws.collect(Settings(regions=("us-east-1",), aws_details=False), NOW, DAY, session)
    vm, disk, ip, db, bucket = batch.assets
    assert vm.cpu == 44 and vm.memory is None and not disk.attached and not ip.attached
    assert db.storage == 50 and bucket.bytes_used == 200
    assert batch.bills[0].amount == 2


def test_azure_pagination_metrics_and_billing():
    c = azure.Azure("sub")
    row = {
        "id": "/subscriptions/sub/resourceGroups/Test",
        "location": "eastus",
        "name": "test",
        "properties": {"instanceView": {"statuses": [{"code": "PowerState/running"}]}},
    }

    def read(url, **kwargs):
        if "json" in kwargs:
            return {
                "properties": {
                    "columns": [
                        {"name": k}
                        for k in [
                            "UsageDate",
                            "PreTaxCost",
                            "ServiceName",
                            "Currency",
                            "ResourceId",
                        ]
                    ],
                    "rows": [[20260317, 4.3, "VM", "USD", row["id"]]],
                }
            }
        if "metrics" in url:
            return {
                "value": [
                    {
                        "name": {"value": name},
                        "timeseries": [
                            {"data": [{"average": value, "timeStamp": "2026-03-17T12:00:00Z"}]}
                        ],
                    }
                    for name, value in [("Percentage CPU", 0), ("Available Memory Percentage", 30)]
                ]
            }
        if "virtualMachines" in url:
            return {"value": [], "nextLink": "second"}
        return {"value": [row] if url == "second" else []}

    c.read = Mock(side_effect=read)
    batch = azure.collect(Settings(), NOW, DAY, c)
    vm = batch.assets[0]
    assert vm.status == "Healthy" and vm.cpu == 0 and vm.memory == 70
    assert batch.bills[0].rid == vm.rid and batch.bills[0].amount == Decimal("4.3")


def test_currency_and_pagination_guard():
    with pytest.raises(ValueError):
        usd(50, "EUR")
    client = azure.Azure("sub")
    with pytest.raises(ValueError):
        client.read("https://example.org/next")
    with pytest.raises(ValueError):
        client.read("/resources", json={})


def test_attachment_state_is_limited_to_disks_and_addresses():
    from app.providers.demo import fixtures

    for provider in ("AWS", "Azure"):
        assets = fixtures(provider, NOW, 1).assets
        for item in assets:
            assert (item.attached is not None) == (
                item.service in {"Managed Disks", "Public IP", "EBS", "Elastic IP"}
            )
        assert len([item for item in assets if item.attached is False]) == 2
