import logging
import os
from contextlib import asynccontextmanager
from datetime import date, timedelta
from pathlib import Path
from threading import Event, Thread
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import delete, select, text

from . import auth, reports
from .analytics import dashboard
from .collector import Collector
from .config import Settings
from .db import Alert, Base, Login, Receipt, Report, database, now

Provider = Literal["All", "AWS", "Azure"]
Format = Literal["pdf", "csv"]
Kind = Literal["Inventory", "Costs", "Recommendations", "Weekly utilization"]


class Credentials(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    password: SecretStr = Field(max_length=512)


def period(start: date | None = None, end: date | None = None):
    today = now().date()
    end = end or today - timedelta(days=1)
    start = start or end - timedelta(days=29)
    if (
        start > end
        or end >= today
        or (end - start).days >= 90
        or start < today - timedelta(days=180)
    ):
        raise HTTPException(422, "Choose 1–90 complete UTC days within the last 180 days")
    return start, end


def download(title, mode, start, end, rows, fmt):
    filename = f"cloudpulse-{mode}-{title.lower().replace(' ', '-')}-{end}.{fmt}"
    return Response(
        reports.render(title, mode, start, end, rows, fmt),
        media_type="application/pdf" if fmt == "pdf" else "text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def create_app(cfg=None, schedule=True):
    cfg = cfg or Settings()
    engine, sessions = database(cfg.database)
    collector = Collector(cfg, sessions)
    stop = Event()

    def job():
        if cfg.mode == "demo":
            stop.wait(cfg.interval * 60)
        while not stop.is_set():
            try:
                collector.run()
            except Exception as exc:
                logging.error("Scheduler failed (%s)", type(exc).__name__)
            stop.wait(cfg.interval * 60)

    @asynccontextmanager
    async def lifespan(app):
        Base.metadata.create_all(engine)
        if os.getenv("GRAFANA_VIEWS") == "true":
            label = "DEMO synthetic" if cfg.mode == "demo" else "LIVE"
            with engine.begin() as conn:
                for view, ts, aggregate, table in [
                    ("spend", "day::timestamp", "sum(amount)", "charges"),
                    ("utilization", "date_trunc('hour',at)", "avg(cpu)", "samples"),
                ]:
                    conn.execute(
                        text(f"""CREATE OR REPLACE VIEW observability.{view} AS
                        SELECT {ts} AS ts, '{label} / ' || provider AS provider, {aggregate} AS value
                        FROM {table} WHERE mode='{cfg.mode}' GROUP BY 1,2""")
                    )
        with sessions() as db:
            auth.bootstrap(db, cfg)
        if cfg.mode == "demo":
            collector.run()
        if schedule:
            thread = Thread(target=job, daemon=True)
            thread.start()
        yield
        stop.set()
        if schedule:
            thread.join(timeout=5)
        engine.dispose()

    app = FastAPI(
        title="CloudPulse API",
        version="1.0.0",
        lifespan=lifespan,
        description="UTC reporting windows, USD charges and read-only cloud observations. Demo data is synthetic. Authenticated mutations require X-CloudPulse: 1.",
    )
    app.state.sessions = sessions
    app.state.cfg = cfg
    app.state.collector = collector

    @app.middleware("http")
    async def protect(request: Request, call_next):
        if (
            request.method not in ("GET", "HEAD", "OPTIONS")
            and request.headers.get("X-CloudPulse") != "1"
        ):
            return JSONResponse({"detail": "Missing X-CloudPulse header"}, 403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        if request.url.path.startswith("/api"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/health")
    def health(db=Depends(auth.session)):
        db.execute(text("SELECT 1"))
        return {"status": "ok", "mode": cfg.mode}

    @app.post("/api/login")
    def login(
        credentials: Credentials,
        request: Request,
        response: Response,
        db=Depends(auth.session),
    ):
        return auth.authenticate(
            db,
            request,
            response,
            credentials.name,
            credentials.password.get_secret_value(),
        )

    @app.post("/api/logout")
    def logout(request: Request, response: Response, db=Depends(auth.session)):
        db.execute(
            delete(Login).where(Login.digest == auth.digest(request.cookies.get(auth.COOKIE, "")))
        )
        db.commit()
        response.delete_cookie(auth.COOKIE)
        return {"ok": True}

    @app.get("/api/me")
    def me(user=Depends(auth.current)):
        return {
            **user,
            "mode": cfg.mode,
            "interval": cfg.interval,
            "tags": cfg.tags,
            "threshold": cfg.cpu_limit,
            "spike": cfg.spike,
            "email": cfg.mode == "live"
            and all(os.getenv(k) for k in ("SMTP_HOST", "SMTP_FROM", "ALERT_EMAIL")),
            "providers": ["AWS", "Azure"] if cfg.mode == "demo" else cfg.providers,
        }

    @app.get("/api/dashboard")
    def overview(
        provider: Provider = "All",
        dates=Depends(period),
        user=Depends(auth.current),
        db=Depends(auth.session),
    ):
        """Latest inventory, selected period costs, recommendations and organization-wide current budget."""
        return dashboard(db, cfg, *dates, provider, now().date())

    @app.post("/api/collect")
    def refresh(user=Depends(auth.require("admin"))):
        if not collector.run():
            raise HTTPException(409, "A collection is already in progress")
        return {"ok": True}

    @app.get("/api/alerts")
    def alerts(user=Depends(auth.current), db=Depends(auth.session)):
        seen = set(db.scalars(select(Receipt.alert_id).filter_by(name=user["name"])))
        return [
            dict(
                id=a.id,
                title=a.title,
                detail=a.detail,
                provider=a.provider,
                severity=a.severity,
                created=a.created.isoformat() + "Z",
                read=a.id in seen,
                resolved=bool(a.resolved),
            )
            for a in db.scalars(
                select(Alert)
                .filter_by(mode=cfg.mode)
                .order_by(Alert.created.desc(), Alert.id.desc())
                .limit(200)
            )
        ]

    @app.post("/api/alerts/read")
    def mark_read(ids: list[int], user=Depends(auth.current), db=Depends(auth.session)):
        for i in db.scalars(
            select(Alert.id).where(Alert.mode == cfg.mode, Alert.id.in_(ids[:200]))
        ):
            db.merge(Receipt(name=user["name"], alert_id=i))
        db.commit()
        return {"ok": True}

    @app.get("/api/reports")
    def archive(user=Depends(auth.current), db=Depends(auth.session)):
        return [
            dict(
                id=r.id,
                kind=r.kind,
                start=r.start,
                end=r.end,
                generated=r.generated.isoformat() + "Z",
            )
            for r in db.execute(
                select(Report.id, Report.kind, Report.start, Report.end, Report.generated)
                .where(Report.mode == cfg.mode)
                .order_by(Report.id.desc())
                .limit(100)
            )
        ]

    @app.get("/api/reports/{report_id}")
    def archived(
        report_id: int,
        format: Format,
        user=Depends(auth.require("analyst")),
        db=Depends(auth.session),
    ):
        report = db.scalar(select(Report).filter_by(id=report_id, mode=cfg.mode))
        if not report:
            raise HTTPException(404, "Report not found")
        return download(report.kind, cfg.mode, report.start, report.end, report.rows, format)

    @app.get("/api/export")
    def export(
        kind: Kind,
        format: Format,
        provider: Provider = "All",
        dates=Depends(period),
        user=Depends(auth.require("analyst")),
        db=Depends(auth.session),
    ):
        data = dashboard(db, cfg, *dates, provider, now().date())
        return download(kind, cfg.mode, *dates, reports.table(data, kind), format)

    static = Path(
        os.getenv("STATIC_DIR", str(Path(__file__).resolve().parents[2] / "frontend" / "dist"))
    )
    if static.exists():
        app.mount("/", StaticFiles(directory=static, html=True), name="console")
    return app


app = create_app()
