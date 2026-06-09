from pathlib import Path

from app.config import Settings


def test_settings_resolve_relative_paths(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("VECTOR_DB_PATH", "custom/vector")
    monkeypatch.setenv("CONTROL_LIBRARY_PATH", "custom/controls")
    monkeypatch.setenv("USE_MOCK_AI", "false")

    settings = Settings.from_env(base_dir=tmp_path)

    assert settings.vector_db_path == (tmp_path / "custom/vector").resolve()
    assert settings.control_library_path == (tmp_path / "custom/controls").resolve()
    assert settings.use_mock_ai is False
