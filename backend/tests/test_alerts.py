import secrets
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from app.alerts import deliver, evaluate
from app.analytics import budget
from app.config import Settings
from app.db import Alert, Base, Charge, database, now
from app.reports import clean


def test_cross_cloud_forecast_and_email_dedup(tmp_path, monkeypatch):
    cfg = Settings(
        mode="live",
        providers=("AWS", "Azure"),
        subscription=secrets.token_hex(16),
        database=f"sqlite:///{tmp_path}/alerts.db",
        budget=Decimal(10),
    )
    engine, sessions = database(cfg.database)
    Base.metadata.create_all(engine)
    at = now().replace(year=2026, day=2, month=5)
    with sessions() as db:
        for provider in ("AWS", "Azure"):
            db.add(
                Charge(
                    day=date(2026, 5, 1),
                    mode="live",
                    provider=provider,
                    service="Compute",
                    amount=Decimal(10),
                    rid="",
                )
            )
            db.commit()
            assert budget(db, cfg, at.date())["forecast"] == (620 if provider == "Azure" else None)
        evaluate(db, cfg, at, [])
        evaluate(db, cfg, at + timedelta(minutes=15), [])
        assert db.query(Alert).count() == 1
        for k in ("SMTP_HOST", "SMTP_FROM", "ALERT_EMAIL"):
            monkeypatch.setenv(k, "test.invalid")
        monkeypatch.delenv("SMTP_USER", raising=False)
        with patch("app.alerts.smtplib.SMTP") as smtp:
            deliver(db, cfg)
            deliver(db, cfg)
            sender = smtp.return_value.__enter__.return_value
            sender.starttls.assert_called_once()
            sender.send_message.assert_called_once()
    engine.dispose()


def test_csv_escapes_formulas():
    for value in ("=1+1", " +1", "@test", "\t-42"):
        assert clean(value).startswith("'")
    assert clean(-3) == "-3"
