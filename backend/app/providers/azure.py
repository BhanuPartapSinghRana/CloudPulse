from datetime import datetime, timedelta
from urllib.parse import urlsplit

import requests
from azure.identity import DefaultAzureCredential
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from . import Asset, Batch, Bill, percent, usd

ARM = "https://management.azure.com"
TYPES = [
    ("Resource Groups", "resourcegroups", "2021-04-01"),
    (
        "Virtual Machines",
        "providers/Microsoft.Compute/virtualMachines",
        "2025-04-01&statusOnly=true",
    ),
    ("Storage Accounts", "providers/Microsoft.Storage/storageAccounts", "2023-05-01"),
    ("Managed Disks", "providers/Microsoft.Compute/disks", "2024-03-02"),
    ("Public IP", "providers/Microsoft.Network/publicIPAddresses", "2024-05-01"),
]


class Azure:
    def __init__(self, subscription):
        self.root = f"/subscriptions/{subscription}"
        self.credential = DefaultAzureCredential(exclude_interactive_browser_credential=True)
        self.client = requests.Session()
        self.client.mount(
            ARM,
            HTTPAdapter(
                max_retries=Retry(
                    total=3,
                    backoff_factor=0.5,
                    status_forcelist=(429, 502, 503, 504),
                    allowed_methods={"GET", "POST"},
                )
            ),
        )

    def read(self, path, **kwargs):
        url = ARM + path if path.startswith("/") else path
        target = urlsplit(url)
        if target.scheme != "https" or target.netloc != "management.azure.com":
            raise ValueError("Unexpected pagination host")
        if (
            "json" in kwargs
            and target.path.lower()
            != f"{self.root}/providers/Microsoft.CostManagement/query".lower()
        ):
            raise ValueError("Only billing queries can use POST")
        token = self.credential.get_token(ARM + "/.default").token
        response = self.client.request(
            "POST" if "json" in kwargs else "GET",
            url,
            headers={"Authorization": "Bearer " + token},
            timeout=(5, 40),
            allow_redirects=False,
            **kwargs,
        )
        response.raise_for_status()
        return response.json()

    def resources(self, path, version):
        url = f"{self.root}/{path}?api-version={version}"
        while url:
            page = self.read(url)
            yield from page["value"]
            url = page.get("nextLink")

    def metrics(self, item, at, batch):
        storage = item.service == "Storage Accounts"
        names = ["UsedCapacity"] if storage else ["Percentage CPU", "Available Memory Percentage"]
        params = {
            "api-version": "2023-10-01",
            "metricnames": ",".join(names),
            "aggregation": "Average",
            "interval": "PT1H" if storage else "PT5M",
            "timespan": (at - timedelta(hours=4 if storage else 0, minutes=15)).isoformat()
            + "Z/"
            + at.isoformat()
            + "Z",
        }
        try:
            data = self.read(item.rid + "/providers/microsoft.insights/metrics", params=params)
            for metric in data["value"]:
                values = [
                    p
                    for series in metric["timeseries"]
                    for p in series["data"]
                    if p.get("average") is not None
                ]
                if not values:
                    continue
                value = max(values, key=lambda p: p["timeStamp"])["average"]
                key = metric["name"]["value"]
                if key == "Percentage CPU":
                    item.cpu = percent(value)
                elif key == "Available Memory Percentage":
                    item.memory = percent(100 - value)
                elif key == "UsedCapacity":
                    item.bytes_used = int(value)
        except Exception:
            batch.warn("Azure Monitor returned incomplete metrics.")

    def billing(self, start, end):
        url = f"{self.root}/providers/Microsoft.CostManagement/query?api-version=2025-03-01"
        body = {
            "type": "ActualCost",
            "timeframe": "Custom",
            "timePeriod": {
                "from": f"{start}T00:00:00Z",
                "to": f"{end - timedelta(days=1)}T23:59:59Z",
            },
            "dataset": {
                "granularity": "Daily",
                "aggregation": {"totalCost": {"name": "PreTaxCost", "function": "Sum"}},
                "grouping": [
                    {"type": "Dimension", "name": key} for key in ("ServiceName", "ResourceId")
                ],
            },
        }
        bills = []
        while url:
            data = self.read(url, json=body)["properties"]
            keys = [col["name"].lower() for col in data["columns"]]
            for row in data["rows"]:
                r = dict(zip(keys, row, strict=True))
                day = datetime.strptime(str(r["usagedate"]), "%Y%m%d").date()
                if start <= day < end:
                    bills.append(
                        Bill(
                            day,
                            r["servicename"] or "Other",
                            (r["resourceid"] or "").lower(),
                            usd(r["pretaxcost"], r["currency"]),
                        )
                    )
            url = data.get("nextLink")
        return bills


def collect(cfg, at, start, client=None):
    client = client or Azure(cfg.subscription)
    batch = Batch()
    for service, path, version in TYPES:
        for r in client.resources(path, version):
            p = r.get("properties", {})
            size = p.get("hardwareProfile", {}).get("vmSize")
            state = p.get("provisioningState", "Unknown")
            status = "Discovered" if state == "Succeeded" else state
            attached = None
            if service == "Virtual Machines":
                codes = [
                    s["code"].split("/")[-1]
                    for s in p.get("instanceView", {}).get("statuses", [])
                    if s.get("code", "").startswith("PowerState/")
                ]
                status = codes[-1].title() if codes else "Unknown"
                if status == "Running":
                    status = "Healthy"
            elif service == "Managed Disks":
                attached = bool(
                    r.get("managedBy")
                    or r.get("managedByExtended")
                    or p.get("diskState") != "Unattached"
                )
            elif service == "Public IP":
                attached = bool(
                    p.get("ipConfiguration")
                    or p.get("natGateway")
                    or p.get("linkedPublicIPAddress")
                    or p.get("servicePublicIPAddress")
                )
            if attached is False:
                status = "Unattached"
            item = Asset(
                r["id"].lower(),
                r["name"],
                service,
                r["location"],
                status,
                r.get("tags") or {},
                size,
                attached,
            )
            if service in ("Virtual Machines", "Storage Accounts"):
                client.metrics(item, at, batch)
            batch.assets.append(item)
    try:
        batch.bills = client.billing(start, at.date())
    except Exception:
        batch.warn(
            "Cost Management unavailable or currency unsupported. Check permissions and billing scope."
        )
    return batch
