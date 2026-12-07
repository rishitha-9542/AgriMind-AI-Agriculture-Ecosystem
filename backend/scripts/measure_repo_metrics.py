"""Measure actual genuine production LOC and Git metrics for AgriMind."""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def count_nonempty_lines(directory: Path, extensions: set[str], exclude_dirs: set[str]) -> int:
    if not directory.exists():
        return 0
    total = 0
    for path in directory.rglob("*"):
        if not path.is_file() or path.suffix not in extensions:
            continue
        if any(part in exclude_dirs for part in path.relative_to(ROOT).parts):
            continue
        lines = [line for line in path.read_text(encoding="utf-8", errors="ignore").splitlines() if line.strip()]
        total += len(lines)
    return total


def git_output(*args: str) -> str:
    res = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=False)
    return res.stdout.strip()


def measure() -> dict:
    backend_models_loc = count_nonempty_lines(ROOT / "backend" / "agrimind" / "models", {".py"}, {"__pycache__"})
    migrations_loc = count_nonempty_lines(ROOT / "backend" / "migrations", {".py"}, {"__pycache__"})
    backend_app_loc = count_nonempty_lines(ROOT / "backend" / "agrimind", {".py"}, {"__pycache__"})
    ml_loc = count_nonempty_lines(ROOT / "ml", {".py"}, {"__pycache__", "datasets", "models"})
    ml_datasets_scripts_loc = count_nonempty_lines(ROOT / "ml" / "datasets", {".py"}, {"__pycache__", "raw", "processed"})
    frontend_loc = count_nonempty_lines(ROOT / "frontend" / "src", {".js", ".jsx", ".css"}, {"test"})

    total_prod_loc = backend_app_loc + migrations_loc + ml_loc + ml_datasets_scripts_loc + frontend_loc

    return {
        "latest_commit": git_output("rev-parse", "--short", "HEAD"),
        "branch": git_output("branch", "--show-current"),
        "main_commits": int(git_output("rev-list", "--count", "main") or 0),
        "head_commits": int(git_output("rev-list", "--count", "HEAD") or 0),
        "loc": {
            "backend_app_py": backend_app_loc,
            "database_models_and_migrations": backend_models_loc + migrations_loc,
            "ml_py": ml_loc + ml_datasets_scripts_loc,
            "frontend_src": frontend_loc,
            "total_production_loc": total_prod_loc,
        },
    }


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
