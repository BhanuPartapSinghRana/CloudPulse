from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal


@dataclass
class Asset:
    rid: str
    name: str
    service: str
    region: str
    status: str
    tags: dict
    size: str | None = None
    attached: bool | None = None
    cpu: float | None = None
    memory: float | None = None
    storage: float | None = None
    bytes_used: int | None = None


@dataclass
class Reading:
    rid: str
    at: datetime
    cpu: float | None
    memory: float | None
    storage: float | None
    status: str


@dataclass
class Bill:
    day: date
    service: str
    rid: str
    amount: Decimal
    estimated: bool = False


@dataclass
class Batch:
    assets: list[Asset] = field(default_factory=list)
    bills: list[Bill] | None = None
    warnings: list[str] = field(default_factory=list)
    history: list[Reading] = field(default_factory=list)

    def warn(self, message):
        if message not in self.warnings:
            self.warnings.append(message)


def usd(amount, currency):
    if currency != "USD":
        raise ValueError("Only USD billing is supported")
    value = Decimal(str(amount))
    if not value.is_finite():
        raise ValueError("Invalid charge")
    return value


def percent(value):
    if value is not None and 0 <= value <= 100:
        return round(value, 2)
    return None
