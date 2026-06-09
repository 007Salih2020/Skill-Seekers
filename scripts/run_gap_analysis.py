# ruff: noqa: E402

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import get_settings
from app.services import build_service_container


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run control gap analysis.")
    parser.add_argument(
        "--framework",
        action="append",
        dest="frameworks",
        help="Framework to analyze. Repeat the flag for multiple frameworks.",
    )
    parser.add_argument("--force", action="store_true", help="Ignore cached control mappings.")
    parser.add_argument(
        "--top-k", type=int, default=4, help="Number of evidence chunks per control."
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    container = build_service_container(get_settings())
    if not container.settings.combined_evidence_path.exists():
        container.ingestion_service.ingest(
            container.settings.sample_input_path, container.settings.processed_dir
        )
    if not container.settings.vector_index_file.exists():
        container.vector_service.build_index()
    analysis = container.mapping_service.run_analysis(
        frameworks=args.frameworks,
        force=args.force,
        top_k=args.top_k,
    )
    print(analysis.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
