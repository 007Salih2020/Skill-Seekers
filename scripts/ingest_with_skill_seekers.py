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
    parser = argparse.ArgumentParser(description="Ingest evidence using Skill Seekers.")
    parser.add_argument("--input", default="data/sample_inputs", help="Input folder to ingest")
    parser.add_argument(
        "--output", default="data/processed", help="Output folder for processed data"
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=60,
        help="Timeout in seconds for each Skill Seekers subprocess invocation",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings = get_settings()
    container = build_service_container(settings)
    summary = container.ingestion_service.ingest(
        args.input, args.output, timeout_seconds=args.timeout
    )
    print(summary.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
