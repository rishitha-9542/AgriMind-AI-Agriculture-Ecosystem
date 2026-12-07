"""Evaluate locally trained crop recommendation and disease detection models."""

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def collect_local_model_evaluations(models_root: str | Path) -> dict:
    """Read all local manifest.json and metrics.json artifacts under models_root."""
    root = Path(models_root)
    summary = {"crop_recommendation": [], "disease_detection": []}
    for task in summary:
        task_dir = root / task
        if not task_dir.exists():
            continue
        for manifest_path in sorted(task_dir.rglob("manifest.json")):
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            artifact = (manifest_path.parent / manifest.get("artifact_file", "")).resolve()
            summary[task].append(
                {
                    "version": manifest.get("version"),
                    "algorithm": manifest.get("algorithm"),
                    "artifact_exists": artifact.is_file(),
                    "metrics": manifest.get("metrics", {}),
                    "trained_at": manifest.get("trained_at"),
                }
            )
    return summary


def main():
    parser = argparse.ArgumentParser(description="Inspect local AgriMind model evaluation summaries.")
    parser.add_argument("--models-root", default=str(PROJECT_ROOT / "ml" / "models"))
    args = parser.parse_args()
    print(json.dumps(collect_local_model_evaluations(args.models_root), indent=2))


if __name__ == "__main__":
    main()
