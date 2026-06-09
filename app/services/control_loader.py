from __future__ import annotations

import json
from pathlib import Path

from app.config import Settings
from app.models.control import Control


class ControlLoader:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._cache: list[Control] | None = None

    def _iter_library_files(self) -> list[Path]:
        return sorted(self.settings.control_library_path.glob("*_controls.json"))

    def load_controls(self, framework: str | None = None) -> list[Control]:
        if self._cache is None:
            controls: list[Control] = []
            for library_path in self._iter_library_files():
                payload = json.loads(library_path.read_text(encoding="utf-8"))
                raw_controls = payload["controls"] if isinstance(payload, dict) else payload
                controls.extend(Control.model_validate(control) for control in raw_controls)
            self._cache = sorted(controls, key=lambda item: (item.framework, item.control_id))

        if framework is None:
            return list(self._cache)
        return [
            control for control in self._cache if control.framework.lower() == framework.lower()
        ]

    def get_control(self, control_id: str) -> Control | None:
        normalized = control_id.lower()
        for control in self.load_controls():
            if control.control_id.lower() == normalized:
                return control
        return None

    def invalidate_cache(self) -> None:
        self._cache = None
