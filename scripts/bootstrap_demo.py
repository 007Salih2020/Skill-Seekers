# ruff: noqa: E402

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import get_settings
from app.services import build_service_container
from scripts.seed_sample_data import seed_sample_data


def bootstrap_demo(force: bool = False) -> dict[str, object]:
    settings = get_settings()
    seed_sample_data(settings)
    container = build_service_container(settings)

    if force or not settings.combined_evidence_path.exists():
        container.ingestion_service.ingest(settings.sample_input_path, settings.processed_dir)
    if force or not settings.vector_index_file.exists():
        container.vector_service.build_index()
    analysis = container.mapping_service.run_analysis(force=force, top_k=4)

    return {
        "generated_at": analysis.generated_at,
        "overall_score": analysis.summary.overall_score,
        "total_controls": analysis.summary.total_controls,
        "report_path": str(settings.markdown_report_path),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Bootstrap the full demo pipeline.")
    parser.add_argument(
        "--force", action="store_true", help="Rebuild ingestion, vectors, and mappings."
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    payload = bootstrap_demo(force=args.force)
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
