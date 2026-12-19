"""Generate local-only secrets once, without printing values or overwriting an existing .env."""

from pathlib import Path
from secrets import token_urlsafe

root = Path(__file__).resolve().parents[1]
path = root / ".env"
if path.exists():
    print("Existing .env left unchanged.")
else:
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write((root / ".env.example").read_text(encoding="utf-8"))
        for name in (
            "POSTGRES_PASSWORD",
            "APP_DB_PASSWORD",
            "METRICS_PASSWORD",
            "GRAFANA_PASSWORD",
            "ADMIN_PASSWORD",
        ):
            f.write(f"{name}={token_urlsafe(32)}\n")
    path.chmod(0o600)
    print("Created .env. Keep it private.")
