# ruff: noqa: E402

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import get_settings
from app.services import build_service_container


def main() -> None:
    container = build_service_container(get_settings())
    analysis = container.mapping_service.load_latest_analysis()
    if analysis is None:
        if not container.settings.combined_evidence_path.exists():
            container.ingestion_service.ingest(
                container.settings.sample_input_path, container.settings.processed_dir
            )
        if not container.settings.vector_index_file.exists():
            container.vector_service.build_index()
        analysis = container.mapping_service.run_analysis(force=False, top_k=4)
    else:
        container.reporting_service.write_reports(analysis)
    print(f"Wrote reports to {container.settings.output_dir}")


if __name__ == "__main__":
    main()
