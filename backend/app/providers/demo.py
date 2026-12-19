"""Deterministic fixtures. None of these values represent actual cloud usage."""

from datetime import datetime, time, timedelta
from decimal import Decimal
from math import sin
from random import Random

from . import Asset, Batch, Bill, Reading

# service, count, illustrative daily dollars per unit
SPEC = {
    "AWS": [
        ("EC2", 38, 4.55),
        ("RDS", 12, 6.35),
        ("S3", 18, 2.6),
        ("EBS", 8, 1.68),
        ("Elastic IP", 4, 0.12),
    ],
    "Azure": [
        ("Virtual Machines", 28, 4.6),
        ("Storage Accounts", 10, 3.35),
        ("Managed Disks", 6, 1.9),
        ("Public IP", 4, 0.13),
        ("Resource Groups", 6, 0),
    ],
}
NAMES = [
    "api-gateway",
    "payments",
    "web-prod",
    "worker",
    "auth",
    "analytics",
    "search",
    "orders",
    "staging",
    "sandbox",
    "events",
    "cache",
]


def fixtures(provider, at, days=180):
    batch = Batch(bills=[])
    aws = provider == "AWS"
    today = at.date()
    for group, (service, count, rate) in enumerate(SPEC[provider]):
        for i in range(count):
            rid = f"demo-{provider.lower()}-{group}-{i:03d}"
            prefix = (
                ("ec2" if aws else "vm")
                if group == 0
                else service.lower().replace(" ", "-").removesuffix("s")
                if service.endswith("s")
                else service.lower().replace(" ", "-")
            )
            name = f"{prefix}-{NAMES[i % len(NAMES)]}-{i // len(NAMES) + 1:02d}"
            region = (
                ["us-east-1", "us-west-2", "eu-west-1"]
                if aws
                else ["eastus", "westeurope", "centralus"]
            )[i % 3]
            tags = {
                "Environment": ["prod", "dev", "stage"][i % 3],
                "Owner": ["Platform", "Commerce", "Data"][i % 3],
            }
            if i == 11:
                tags.pop("Owner")
            compute = group == 0 or service == "RDS"
            size = (
                (
                    ["m6i.large", "t3.medium", "c6i.xlarge"]
                    if aws
                    else ["Standard_D4s_v5", "Standard_B2s", "Standard_D8s_v5"]
                )[i % 3]
                if group == 0
                else None
            )
            attached = (
                (i > 0) if service in {"Elastic IP", "EBS", "Public IP", "Managed Disks"} else None
            )
            state = "Unattached" if attached is False else "Healthy"
            for offset in range(days - 1, -1, -1):
                day = today - timedelta(days=offset)
                t = day.toordinal()
                rng = Random(f"{rid}:{t}")
                cpu = memory = storage = used = None
                status = state
                if compute:
                    cpu = round(38 + i % 7 * 4 + sin(t * 0.7) * 7 + rng.uniform(-15, 15), 1)
                    memory = round(36 + i % 5 * 6 + rng.uniform(-10, 10), 1)
                    if group == 0:
                        if i in (8, 9, 10):
                            cpu = round([4, 0.5, 12][i - 8] + rng.random(), 1)
                            memory = round(15 + rng.random() * 6, 1)
                        if i == 0 and offset == 0 or i == 4 and aws and offset == 0:
                            cpu = round(89 + i + rng.random() * 3, 1)
                            status = "Warning"
                        if i == 12 and offset == 0:
                            status, cpu, memory = "Stopped", None, None
                if service in ("RDS", "S3", "Storage Accounts"):
                    used = int((220 + i * 12 + rng.random() * 20) * 1024**3)
                    storage = round(used / (600 * 1024**3) * 100, 1) if service == "RDS" else None
                if offset:
                    batch.history.append(
                        Reading(
                            rid,
                            datetime.combine(day, time(12)),
                            cpu,
                            memory,
                            storage,
                            status,
                        )
                    )
                    if rate:
                        phase = 0 if aws else 1.7
                        wave = (
                            1
                            + 0.115 * sin(0.45 * t + phase)
                            + 0.08 * sin(t * 1.5 + phase)
                            + 0.055 * sin(t * 0.19)
                            + 0.06 * sin(t * 2.13 + phase)
                        )
                        trend = 1 - (offset - 1) * 0.0022
                        if offset == 1 and aws:
                            wave *= 1.43
                        cost = (
                            rate * (1 + i % 4 * 0.09) * wave * trend * (0.84 + 0.32 * rng.random())
                        )
                        batch.bills.append(Bill(day, service, rid, Decimal(f"{cost:.2f}")))
                else:
                    batch.assets.append(
                        Asset(
                            rid,
                            name,
                            service,
                            region,
                            status,
                            tags,
                            size,
                            attached,
                            cpu,
                            memory,
                            storage,
                            used,
                        )
                    )
    return batch
