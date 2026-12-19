import os
from dataclasses import dataclass
from decimal import Decimal

from dotenv import load_dotenv

load_dotenv()


def items(key: str, default=""):
    return tuple(x.strip() for x in os.getenv(key, default).split(",") if x.strip())


@dataclass(frozen=True)
class Settings:
    mode: str = os.getenv("CLOUDPULSE_MODE", "demo")
    database: str = os.getenv("DATABASE_URL", "sqlite:///./cloudpulse.db")
    interval: int = int(os.getenv("COLLECTION_MINUTES", "60"))
    providers: tuple = items("LIVE_PROVIDERS")
    regions: tuple = items("AWS_REGIONS", "us-east-1")
    subscription: str = os.getenv("AZURE_SUBSCRIPTION_ID", "")
    tags: tuple = items("REQUIRED_TAGS", "Environment,Owner")
    budget: Decimal | None = (
        Decimal(os.environ["MONTHLY_BUDGET_USD"]) if os.getenv("MONTHLY_BUDGET_USD") else None
    )
    secure: bool = os.getenv("SECURE_COOKIES", "false").lower() == "true"
    cpu_limit: int = int(os.getenv("CPU_THRESHOLD", "85"))
    budget_limit: int = int(os.getenv("BUDGET_THRESHOLD", "80"))
    spike: int = int(os.getenv("COST_INCREASE_PERCENT", "30"))
    aws_details: bool = os.getenv("AWS_RESOURCE_COSTS", "false").lower() == "true"

    def __post_init__(self):
        if self.mode not in ("demo", "live") or self.interval < 5:
            raise ValueError("Invalid CLOUDPULSE_MODE or COLLECTION_MINUTES")
        if self.mode == "live":
            if not self.providers or not set(self.providers) <= {"AWS", "Azure"}:
                raise ValueError("Choose AWS and/or Azure in LIVE_PROVIDERS")
            if "Azure" in self.providers:
                from uuid import UUID

                UUID(self.subscription)
            if "AWS" in self.providers and not self.regions:
                raise ValueError("Set AWS_REGIONS")
        if not 0 < self.cpu_limit <= 100 or not 0 < self.budget_limit <= 100 or self.spike < 1:
            raise ValueError("Invalid alert thresholds")
        if self.budget is not None and self.budget <= 0:
            raise ValueError("Budget must be positive")

    @property
    def limit(self):
        return self.budget or (Decimal(16000) if self.mode == "demo" else None)
