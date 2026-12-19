import logging
import os
import smtplib
import ssl
from datetime import timedelta
from email.message import EmailMessage

from sqlalchemy import func, select

from .analytics import budget, increase
from .db import Alert, Charge, Resource, Sync, now


def evaluate(db, cfg, at, changes):
    signals = {}

    def add(key, p, title, detail, severity="Warning"):
        signals[key] = (p, title, detail, severity)

    for item in db.scalars(select(Resource).filter_by(mode=cfg.mode)):
        if item.cpu is not None and item.cpu >= cfg.cpu_limit:
            add(
                f"cpu:{item.provider}:{item.rid}",
                item.provider,
                "High CPU utilization",
                f"{item.name} reached {item.cpu:.1f}% CPU. Threshold {cfg.cpu_limit}%.",
                "Critical",
            )
    for p, rid, name, old, new in changes:
        add(
            f"state:{p}:{rid}:{at.isoformat()}",
            p,
            "Availability changed",
            f"{name} changed from {old} to {new}.",
            "Info" if new == "Healthy" else "Warning",
        )
    end = at.date() - timedelta(days=1)
    for p in db.scalars(select(Sync.provider).where(Sync.mode == cfg.mode)):
        values = dict(
            db.execute(
                select(Charge.day, func.sum(Charge.amount))
                .filter_by(mode=cfg.mode, provider=p)
                .where(Charge.day.between(end - timedelta(days=7), end))
                .group_by(Charge.day)
            ).all()
        )
        detail = increase(values, end, cfg.spike)
        if detail:
            add(f"spike:{p}:{end}", p, "Unexpected cost increase", detail, "Critical")
    b = budget(db, cfg, at.date())
    if b["limit"] and b["spent"] is not None and b["spent"] >= b["limit"] * cfg.budget_limit / 100:
        add(
            "budget:" + b["month"],
            "All",
            "Budget threshold reached",
            f"USD {b['spent']:,.2f} spent against USD {b['limit']:,.2f}. Threshold {cfg.budget_limit}%.",
        )
    for alert in db.scalars(select(Alert).filter_by(mode=cfg.mode, resolved=None)):
        if alert.key in signals:
            _, _, alert.detail, _ = signals.pop(alert.key)
        else:
            alert.resolved = at
    for key, (p, title, detail, severity) in signals.items():
        db.add(
            Alert(
                mode=cfg.mode,
                key=key,
                provider=p,
                title=title,
                detail=detail,
                severity=severity,
                created=at,
            )
        )
    db.commit()


def deliver(db, cfg):
    if cfg.mode != "live" or not all(
        os.getenv(k) for k in ("SMTP_HOST", "SMTP_FROM", "ALERT_EMAIL")
    ):
        return
    pending = list(db.scalars(select(Alert).filter_by(mode="live", emailed=None, resolved=None)))
    if not pending:
        return
    msg = EmailMessage()
    msg["From"] = os.environ["SMTP_FROM"]
    msg["To"] = os.environ["ALERT_EMAIL"]
    msg["Subject"] = f"[CloudPulse] {len(pending)} new cloud alerts"
    msg.set_content("\n\n".join(f"{a.provider} | {a.title}\n{a.detail}" for a in pending))
    try:
        with smtplib.SMTP(
            os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "587")), timeout=20
        ) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if os.getenv("SMTP_USER"):
                smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            smtp.send_message(msg)
        for a in pending:
            a.emailed = now()
        db.commit()
    except Exception as exc:
        logging.error("SMTP failed (%s). Pending active alerts will retry.", type(exc).__name__)
