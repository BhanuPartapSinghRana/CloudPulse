import io
import secrets
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.analytics import budget, delta, increase, money
from app.auth import set_user
from app.config import Settings
from app.db import Charge, now
from app.main import create_app
from app.providers import Asset, Batch, Bill

HEAD = {"X-CloudPulse": "1"}


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    app = create_app(
        Settings(
            mode="demo", database=f"sqlite:///{tmp_path_factory.mktemp('db')}/demo.db", secure=False
        ),
        False,
    )
    with patch("boto3.Session", side_effect=AssertionError()), TestClient(app) as client:
        yield client


def test_scope(demo):
    data = demo.get("/api/dashboard").json()
    assert data["mode"] == "demo" and len(data["series"]) == 30
    assert sum(r["cost"] for r in data["services"]) == pytest.approx(data["total"])
    assert sum(r["cost"] for r in data["breakdown"]) == pytest.approx(data["total"])
    assert sum(r["cost"] for r in data["providers"]) == pytest.approx(data["total"])
    assert sum(r["cost"] for r in data["monthly"]) == pytest.approx(data["total"])
    assert sum(r["total"] for r in data["series"]) == pytest.approx(data["total"])
    for provider in ["AWS", "Azure"]:
        d = demo.get("/api/dashboard", params={"provider": provider}).json()
        assert all(r["provider"] == provider for r in d["inventory"] + d["advice"])
        assert len(d["providers"]) == 1
        assert d["budget"] == data["budget"]


def test_rules_and_no_double_count(demo):
    data = demo.get("/api/dashboard").json()
    types = {r["title"] for r in data["advice"]}
    assert {
        "Underutilized VM",
        "Idle virtual machine",
        "Potentially oversized VM",
        "Unattached storage",
        "Unused public IP",
        "Missing required tags",
    } <= types
    priced = [r for r in data["advice"] if r["savings"] is not None]
    assert len({r["rid"] for r in priced}) == len(priced)
    assert data["savings"] == pytest.approx(sum(r["savings"] for r in priced))
    assert all(r["evidence"] for r in data["advice"])


def test_reject_invalid_dates(demo):
    assert demo.get("/api/dashboard?start=2020-01-01").status_code == 422
    assert demo.get("/api/dashboard?provider=Other").status_code == 422


def test_notifications(demo):
    rows = demo.get("/api/alerts").json()
    assert rows and any(a["title"] == "Availability changed" for a in rows)
    assert demo.post("/api/alerts/read", json=[]).status_code == 403
    assert demo.post("/api/alerts/read", headers=HEAD, json=[rows[0]["id"]]).is_success
    assert demo.get("/api/alerts").json()[0]["read"]
    assert demo.post("/api/collect", headers=HEAD).status_code == 403


def test_reports(demo):
    archive = demo.get("/api/reports").json()
    assert len(archive) == 4
    for report in archive:
        result = demo.get(f"/api/reports/{report['id']}?format=pdf")
        pdf = PdfReader(io.BytesIO(result.content))
        assert "SYNTHETIC" in pdf.pages[0].extract_text()
        assert all(p.extract_text() for p in pdf.pages)
    csv = demo.get("/api/export?kind=Costs&format=csv&provider=Azure").content
    assert b"SYNTHETIC" in csv and b"AWS" not in csv
    assert demo.get("/api/reports/999?format=csv").status_code == 404


@pytest.fixture
def live(tmp_path, monkeypatch):
    pwd = secrets.token_urlsafe()
    monkeypatch.setenv("ADMIN_USER", "operator")
    monkeypatch.setenv("ADMIN_PASSWORD", pwd)
    monkeypatch.delenv("SMTP_HOST", raising=False)
    app = create_app(
        Settings(
            mode="live",
            providers=("AWS",),
            database=f"sqlite:///{tmp_path}/live.db",
            secure=False,
            budget=Decimal("1"),
        ),
        False,
    )
    with TestClient(app) as client:
        with app.state.sessions() as db:
            set_user(db, "reader", pwd, "viewer")
        yield client, pwd


def test_rbac(live):
    c, pwd = live
    assert c.get("/api/dashboard").status_code == 401
    assert (
        c.post(
            "/api/login", headers=HEAD, json={"name": "reader", "password": secrets.token_hex()}
        ).status_code
        == 401
    )
    res = c.post("/api/login", headers=HEAD, json={"name": "reader", "password": pwd})
    assert "HttpOnly" in res.headers["set-cookie"]
    assert c.get("/api/dashboard").json()["total"] is None
    assert c.get("/api/export?kind=Inventory&format=csv").status_code == 403
    assert c.post("/api/collect", headers=HEAD).status_code == 403
    c.post("/api/logout", headers=HEAD)
    assert c.get("/api/me").status_code == 401


def test_failed_refresh_retains_snapshot(live):
    c, pwd = live
    asset = Asset("i-demo", "worker", "EC2", "us-east-1", "Healthy", {}, cpu=99)
    day = now().date() - timedelta(days=1)
    batch = Batch([asset], [Bill(day, "EC2", "i-demo", Decimal(4))])
    c.post("/api/login", headers=HEAD, json={"name": "operator", "password": pwd})
    with patch("app.providers.aws.collect", side_effect=[batch, TimeoutError()]):
        for _ in range(2):
            assert c.post("/api/collect", headers=HEAD).is_success
    data = c.get("/api/dashboard").json()
    assert data["total"] == 4 and data["sync"][0]["warnings"]
    assert data["savings"] is None and len(data["inventory"]) == 1
    assert sum(a["title"] == "High CPU utilization" for a in c.get("/api/alerts").json()) == 1


def test_accounting():
    assert money(Decimal("1.005")) == 1.01
    assert delta(10, 0) is None and delta(15, 10) == 50
    end = date(2026, 1, 10)
    history = {end - timedelta(days=i): Decimal("10") for i in range(1, 8)}
    assert increase(history, end, 30) is None
    history[end] = Decimal("13")
    assert "30.0%" in increase(history, end, 30)


def test_forecast_requires_coverage(live):
    c, _ = live
    with c.app.state.sessions() as db:
        today = date(2024, 2, 3)
        for i in (1, 2):
            db.add(
                Charge(
                    day=today - timedelta(days=i),
                    mode="live",
                    provider="AWS",
                    service="EC2",
                    rid="",
                    amount=Decimal("2.00"),
                )
            )
            db.commit()
            assert budget(db, c.app.state.cfg, today)["forecast"] == (58 if i == 2 else None)
