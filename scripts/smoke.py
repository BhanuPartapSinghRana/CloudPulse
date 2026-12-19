"""Local synthetic Compose verification. Never contact cloud endpoints."""

from base64 import b64encode
from http.client import HTTPConnection
import json
import os
from pathlib import Path
from time import sleep

env = {}
for line in (
    (Path(__file__).resolve().parents[1] / ".env")
    .read_text(encoding="utf-8")
    .splitlines()
):
    if not line.startswith("#") and "=" in line:
        key, value = line.split("=", 1)
        env[key] = os.getenv(key, value.strip())

if env.get("CLOUDPULSE_MODE") != "demo":
    raise SystemExit("This smoke test requires demo mode.")
api = int(os.getenv("CLOUDPULSE_PORT", env.get("CLOUDPULSE_PORT", 8080)))
grafana = int(os.getenv("GRAFANA_PORT", env.get("GRAFANA_PORT", 3000)))


def fetch(port, path, headers=None, raw=False):
    conn = HTTPConnection("127.0.0.1", port, timeout=30)
    try:
        conn.request("GET", path, headers=headers or {})
        response = conn.getresponse()
        assert response.status == 200, (path, response.status)
        data = response.read()
        return data if raw else json.loads(data)
    finally:
        conn.close()


assert fetch(api, "/api/health")["mode"] == "demo"
assert b"CloudPulse" in fetch(api, "/", raw=True)
d = fetch(api, "/api/dashboard")
assert len(d["inventory"]) == 134 and len(d["series"]) == 30
assert d["billingDays"] == 30 and d["mode"] == "demo"
assert all(not s["warnings"] for s in d["sync"])
for key in ("services", "providers", "monthly", "breakdown"):
    assert abs(sum(r["cost"] for r in d[key]) - d["total"]) < 0.01, key
for p in ("AWS", "Azure"):
    filtered = fetch(api, "/api/dashboard?provider=" + p)
    assert filtered["inventory"] and all(
        v["provider"] == p for v in filtered["inventory"]
    )
assert len(fetch(api, "/api/reports")) >= 4
assert fetch(api, "/api/export?kind=Costs&format=pdf", raw=True).startswith(b"%PDF")
assert b"SYNTHETIC" in fetch(api, "/api/export?kind=Inventory&format=csv", raw=True)
print("Dashboard, inventory, cost reconciliation, reports and downloads passed.")
for attempt in range(30):
    try:
        if fetch(grafana, "/api/health")["database"] == "ok":
            break
    except (OSError, AssertionError):
        pass
    sleep(2)
else:
    raise RuntimeError("Grafana is not ready")
credentials = b64encode(("admin:" + env["GRAFANA_PASSWORD"]).encode()).decode()
headers = {"Authorization": "Basic " + credentials}
assert (
    len(
        fetch(grafana, "/api/dashboards/uid/cloudpulse", headers)["dashboard"]["panels"]
    )
    == 2
)
health = fetch(grafana, "/api/datasources/uid/pulse-pg/health", headers)
assert health["status"] == "OK", health["status"]
print("Grafana dashboard and PostgreSQL datasource health passed.")
