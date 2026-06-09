# ruff: noqa: E402

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import Settings, get_settings
from app.utils.helpers import utc_now_iso

REQUIRED_SAMPLE_FILES = [
    "data/sample_inputs/policies/access_control_policy.md",
    "data/sample_inputs/policies/ai_governance_policy.md",
    "data/sample_inputs/repo/README.md",
    "data/sample_inputs/repo/src/main.py",
    "data/sample_inputs/pipelines/azure-pipelines.yml",
    "data/sample_inputs/iac/main.tf",
    "data/sample_inputs/docs/security_architecture.md",
]


def seed_sample_data(settings: Settings | None = None) -> dict[str, object]:
    active_settings = settings or get_settings()
    active_settings.ensure_directories()

    missing_files = [
        path for path in REQUIRED_SAMPLE_FILES if not (active_settings.base_dir / path).exists()
    ]
    if missing_files:
        raise FileNotFoundError(f"Required sample files are missing: {missing_files}")

    manifest = {
        "generated_at": utc_now_iso(),
        "sample_root": str(active_settings.sample_input_path),
        "control_library_path": str(active_settings.control_library_path),
        "files_verified": REQUIRED_SAMPLE_FILES,
    }
    manifest_path = active_settings.cache_dir / "sample_data_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    manifest = seed_sample_data()
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
