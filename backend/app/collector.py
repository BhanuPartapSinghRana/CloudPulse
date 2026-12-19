import logging
from collections import defaultdict
from dataclasses import asdict
from datetime import timedelta
from decimal import Decimal
from threading import Lock

from sqlalchemy import delete, insert, select

from . import alerts, reports
from .db import Alert, Charge, FixtureRevision, Receipt, Report, Resource, Sample, Sync, now
from .providers.demo import fixtures


class Collector:
    def __init__(self, cfg, sessions):
        self.cfg = cfg
        self.sessions = sessions
        self.lock = Lock()

    def run(self):
        if not self.lock.acquire(False):
            return False
        try:
            with self.sessions() as db:
                self.collect(db, now())
            return True
        finally:
            self.lock.release()

    def collect(self, db, at):
        cfg = self.cfg
        changes = []
        if cfg.mode == "demo":
            # Rebuild synthetic history on fixture format changes. Live rows are never reset.
            revision = 1
            if not db.get(FixtureRevision, revision):
                db.execute(
                    delete(Receipt).where(
                        Receipt.alert_id.in_(select(Alert.id).filter_by(mode="demo"))
                    )
                )
                for model in (Charge, Resource, Sample, Sync, Alert, Report):
                    db.execute(delete(model).where(model.mode == "demo"))
                db.add(FixtureRevision(version=revision))
                db.commit()
            sources = {"AWS": None, "Azure": None}
        else:
            from .providers import aws, azure

            sources = {p: {"AWS": aws, "Azure": azure}[p] for p in cfg.providers}
        for p, adapter in sources.items():
            key = dict(mode=cfg.mode, provider=p)
            sync = db.get(Sync, key) or Sync(**key)
            if cfg.mode == "demo" and sync.collected and sync.collected.date() == at.date():
                continue
            try:
                first = sync.billed is None
                days = 180 if first else min(180, max(14, (at - sync.billed).days + 2))
                start = at.date() - timedelta(days=days)
                batch = (
                    fixtures(p, at, days) if cfg.mode == "demo" else adapter.collect(cfg, at, start)
                )
                previous = {r.rid: r.status for r in db.scalars(select(Resource).filter_by(**key))}
                local = []
                db.execute(delete(Resource).filter_by(**key))
                records = []
                history = [dict(**key, **asdict(o)) for o in batch.history] if first else []
                for o in batch.assets:
                    records.append(dict(**key, observed=at, **asdict(o)))
                    history.append(
                        dict(
                            **key,
                            rid=o.rid,
                            at=at,
                            cpu=o.cpu,
                            memory=o.memory,
                            storage=o.storage,
                            status=o.status,
                        )
                    )
                    old = previous.pop(o.rid, None)
                    if first and cfg.mode == "demo" and o.status == "Stopped":
                        old = "Healthy"
                    if old and old != o.status and o.status != "Unknown":
                        local.append((p, o.rid, o.name, old, o.status))
                local.extend(
                    (p, rid, rid, status, "No longer listed") for rid, status in previous.items()
                )
                if records:
                    db.execute(
                        insert(Resource),
                        records,
                        execution_options={"render_nulls": True},
                    )
                    db.execute(
                        insert(Sample),
                        history,
                        execution_options={"render_nulls": True},
                    )
                if batch.bills is not None:
                    grouped = defaultdict(Decimal)
                    flags = set()
                    for line in batch.bills:
                        k = (line.day, line.service, line.rid)
                        grouped[k] += line.amount
                        if line.estimated:
                            flags.add(k)
                    if grouped:
                        db.execute(
                            delete(Charge)
                            .filter_by(**key)
                            .where(Charge.day.in_({k[0] for k in grouped}))
                        )
                        db.execute(
                            insert(Charge),
                            [
                                dict(
                                    **key,
                                    day=d,
                                    service=s,
                                    rid=r,
                                    amount=v,
                                    estimated=(d, s, r) in flags,
                                )
                                for (d, s, r), v in grouped.items()
                            ],
                        )
                        sync.billed = at
                    else:
                        batch.warn("No billing rows returned. Prior data retained.")
                sync.collected = at
                sync.attempted = at
                sync.warnings = batch.warnings
                db.add(sync)
                db.commit()
                changes.extend(local)
            except Exception as exc:
                db.rollback()
                logging.error("%s collection failed (%s)", p, type(exc).__name__)
                if cfg.mode == "demo":
                    raise
                sync = db.get(Sync, key) or Sync(**key)
                sync.attempted = at
                sync.warnings = [
                    f"Inventory refresh failed ({type(exc).__name__}). Check identity, network and permissions."
                ]
                db.add(sync)
                db.commit()
        db.execute(
            delete(Sample).where(Sample.mode == cfg.mode, Sample.at < at - timedelta(days=181))
        )
        alerts.evaluate(db, cfg, at, changes)
        alerts.deliver(db, cfg)
        if db.scalar(
            select(Sync.provider).filter_by(mode=cfg.mode).where(Sync.collected.is_not(None))
        ):
            reports.schedule(db, cfg, at.date())
