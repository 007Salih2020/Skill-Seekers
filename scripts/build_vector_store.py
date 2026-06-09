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
    chunk_count = container.vector_service.build_index()
    print(f"Built vector store with {chunk_count} chunks at {container.settings.vector_db_path}")


if __name__ == "__main__":
    main()
