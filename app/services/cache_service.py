from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


class CacheService:
    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = cache_dir / "mappings"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _cache_path(self, namespace: str, key: str) -> Path:
        digest = hashlib.sha1(f"{namespace}:{key}".encode()).hexdigest()
        return self.cache_dir / f"{namespace}_{digest}.json"

    def get_json(self, namespace: str, key: str) -> dict[str, Any] | None:
        path = self._cache_path(namespace, key)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def set_json(self, namespace: str, key: str, payload: dict[str, Any]) -> Path:
        path = self._cache_path(namespace, key)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path
