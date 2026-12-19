"""Package source only. Never include local environment files, state, or databases."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parents[1]
patterns = (
    ".github/workflows/*.yml",
    ".dockerignore",
    ".env.example",
    ".gitattributes",
    ".gitignore",
    "Dockerfile",
    "LICENSE",
    "README.md",
    "compose*.yaml",
    "backend/app/**/*.py",
    "backend/tests/*.py",
    "backend/pyproject.toml",
    "backend/requirements*.txt",
    "frontend/index.html",
    "frontend/package*.json",
    "frontend/tsconfig.json",
    "frontend/vite.config.ts",
    "frontend/src/*.ts",
    "frontend/src/*.tsx",
    "frontend/src/*.css",
    "frontend/public/*.svg",
    "infra/*/main.tf",
    "infra/*/.terraform.lock.hcl",
    "infra/modules/*/main.tf",
    "ops/**/*.json",
    "ops/**/*.yaml",
    "ops/*.sql",
    "docs/*.md",
    "docs/cloudpulse-banner.webp",
    "docs/cloudpulse-social-preview.png",
    "docs/badges/*.svg",
    "docs/badges/README.md",
    "docs/features/*.svg",
    "docs/features/LICENSE",
    "docs/diagrams/cloud-architecture.svg",
    "docs/diagrams/data-flow.svg",
    "docs/screenshots/cloudpulse-demo.gif",
    "docs/screenshots/overview.png",
    "docs/screenshots/cost-analytics.png",
    "docs/screenshots/resources.png",
    "docs/screenshots/optimization.png",
    "scripts/*.py",
)
files = sorted({p for pattern in patterns for p in root.glob(pattern) if p.is_file()})
output = root / "output" / "CloudPulse-source.zip"
output.parent.mkdir(exist_ok=True)
with ZipFile(output, "w", ZIP_DEFLATED) as archive:
    for path in files:
        archive.write(path, path.relative_to(root).as_posix())
with ZipFile(output) as archive:
    assert archive.testzip() is None
    assert ".env" not in archive.namelist()
    assert {
        "frontend/package-lock.json",
        "backend/app/main.py",
        "LICENSE",
        "README.md",
    } <= set(archive.namelist())
print(f"Verified {len(files)} source files in {output.name}")
