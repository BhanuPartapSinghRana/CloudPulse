from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    DateTime,
    Numeric,
    String,
    UniqueConstraint,
    create_engine,
    event,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, sessionmaker
from sqlalchemy.orm import mapped_column as col


def now():
    return datetime.now(UTC).replace(tzinfo=None)


class Base(DeclarativeBase):
    type_annotation_map = {
        datetime: DateTime(),
        dict: JSON,
        list: JSON,
        Decimal: Numeric(24, 10),
    }


class FixtureRevision(Base):
    __tablename__ = "demo_revision"
    version: Mapped[int] = col(primary_key=True)


class User(Base):
    __tablename__ = "users"
    name: Mapped[str] = col(String(80), primary_key=True)
    role: Mapped[str]
    password_hash: Mapped[str]


class Login(Base):
    __tablename__ = "sessions"
    digest: Mapped[str] = col(primary_key=True)
    name: Mapped[str] = col(index=True)
    expires: Mapped[datetime]


class Scope:
    mode: Mapped[str] = col(primary_key=True)
    provider: Mapped[str] = col(primary_key=True)


class Sync(Scope, Base):
    __tablename__ = "sync_status"
    attempted: Mapped[datetime]
    collected: Mapped[datetime | None]
    billed: Mapped[datetime | None]
    warnings: Mapped[list]


class Resource(Scope, Base):
    __tablename__ = "resources"
    rid: Mapped[str] = col(primary_key=True)
    name: Mapped[str] = col(index=True)
    service: Mapped[str]
    region: Mapped[str]
    status: Mapped[str]
    tags: Mapped[dict]
    size: Mapped[str | None]
    attached: Mapped[bool | None]
    cpu: Mapped[float | None]
    memory: Mapped[float | None]
    storage: Mapped[float | None]
    bytes_used: Mapped[int | None] = col("bytes_used", Numeric(24, 0))
    observed: Mapped[datetime]


class Sample(Scope, Base):
    __tablename__ = "samples"
    rid: Mapped[str] = col(primary_key=True)
    at: Mapped[datetime] = col(primary_key=True, index=True)
    cpu: Mapped[float | None]
    memory: Mapped[float | None]
    storage: Mapped[float | None]
    status: Mapped[str]


class Charge(Scope, Base):
    __tablename__ = "charges"
    day: Mapped[date] = col(primary_key=True, index=True)
    service: Mapped[str] = col(primary_key=True)
    rid: Mapped[str] = col(primary_key=True, default="")
    amount: Mapped[Decimal]
    estimated: Mapped[bool] = col(default=False)


class Alert(Base):
    __tablename__ = "alerts"
    id: Mapped[int] = col(primary_key=True)
    mode: Mapped[str] = col(index=True)
    provider: Mapped[str]
    key: Mapped[str] = col(index=True)
    title: Mapped[str]
    detail: Mapped[str]
    severity: Mapped[str]
    created: Mapped[datetime] = col(default=now)
    resolved: Mapped[datetime | None]
    emailed: Mapped[datetime | None]


class Receipt(Base):
    __tablename__ = "receipts"
    name: Mapped[str] = col(primary_key=True)
    alert_id: Mapped[int] = col(primary_key=True)


class Report(Base):
    __tablename__ = "reports"
    __table_args__ = (UniqueConstraint("mode", "kind", "start", "end"),)
    id: Mapped[int] = col(primary_key=True)
    mode: Mapped[str]
    kind: Mapped[str]
    start: Mapped[date]
    end: Mapped[date]
    generated: Mapped[datetime] = col(default=now)
    rows: Mapped[list]


def database(url):
    engine = create_engine(url, pool_pre_ping=True)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def setup(conn, _):
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=30000")

    return engine, sessionmaker(engine, expire_on_commit=False)
