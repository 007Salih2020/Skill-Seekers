from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")


def _as_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _resolve_path(base_dir: Path, raw_value: str | Path | None, default: str) -> Path:
    candidate = Path(raw_value) if raw_value else Path(default)
    if not candidate.is_absolute():
        candidate = base_dir / candidate
    return candidate.resolve()


class Settings(BaseModel):
    project_name: str = "CONTROLBRIDGE-AI"
    environment: str = "local"
    azure_openai_api_key: str | None = None
    azure_openai_endpoint: str | None = None
    azure_openai_deployment: str | None = None
    azure_openai_api_version: str = "2024-10-21"
    embedding_deployment: str | None = None
    skill_seekers_cmd: str = "skill-seekers"
    use_mock_ai: bool = True
    base_dir: Path = Field(default=BASE_DIR)
    vector_db_path: Path = Field(default=BASE_DIR / "data/cache/vector_store")
    control_library_path: Path = Field(default=BASE_DIR / "data/sample_controls")
    sample_input_path: Path = Field(default=BASE_DIR / "data/sample_inputs")
    processed_dir: Path = Field(default=BASE_DIR / "data/processed")
    cache_dir: Path = Field(default=BASE_DIR / "data/cache")
    output_dir: Path = Field(default=BASE_DIR / "data/outputs")
    prompt_dir: Path = Field(default=BASE_DIR / "app/prompts")
    streamlit_port: int = 8501
    api_port: int = 8000

    @property
    def azure_configured(self) -> bool:
        return all(
            [
                self.azure_openai_api_key,
                self.azure_openai_endpoint,
                self.azure_openai_deployment,
                self.embedding_deployment,
            ]
        )

    @property
    def combined_evidence_path(self) -> Path:
        return self.processed_dir / "combined_evidence.json"

    @property
    def ingestion_summary_path(self) -> Path:
        return self.processed_dir / "ingestion_summary.json"

    @property
    def analysis_cache_path(self) -> Path:
        return self.cache_dir / "latest_analysis.json"

    @property
    def markdown_report_path(self) -> Path:
        return self.output_dir / "audit_report.md"

    @property
    def json_report_path(self) -> Path:
        return self.output_dir / "gap_analysis.json"

    @property
    def csv_report_path(self) -> Path:
        return self.output_dir / "control_mapping.csv"

    @property
    def vector_index_file(self) -> Path:
        return self.vector_db_path / "faiss.index"

    @property
    def vector_metadata_file(self) -> Path:
        return self.vector_db_path / "metadata.json"

    def ensure_directories(self) -> None:
        for path in [
            self.vector_db_path,
            self.control_library_path,
            self.sample_input_path,
            self.processed_dir,
            self.cache_dir,
            self.output_dir,
            self.prompt_dir,
        ]:
            path.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_env(cls, **overrides: Any) -> Settings:
        base_dir = Path(overrides.get("base_dir", BASE_DIR)).resolve()
        values: dict[str, Any] = {
            "project_name": os.getenv("PROJECT_NAME", "CONTROLBRIDGE-AI"),
            "environment": os.getenv("ENVIRONMENT", "local"),
            "azure_openai_api_key": os.getenv("AZURE_OPENAI_API_KEY") or None,
            "azure_openai_endpoint": os.getenv("AZURE_OPENAI_ENDPOINT") or None,
            "azure_openai_deployment": os.getenv("AZURE_OPENAI_DEPLOYMENT") or None,
            "azure_openai_api_version": os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21"),
            "embedding_deployment": os.getenv("EMBEDDING_DEPLOYMENT") or None,
            "skill_seekers_cmd": os.getenv("SKILL_SEEKERS_CMD", "skill-seekers"),
            "use_mock_ai": _as_bool(os.getenv("USE_MOCK_AI"), True),
            "base_dir": base_dir,
            "vector_db_path": _resolve_path(
                base_dir, os.getenv("VECTOR_DB_PATH"), "data/cache/vector_store"
            ),
            "control_library_path": _resolve_path(
                base_dir, os.getenv("CONTROL_LIBRARY_PATH"), "data/sample_controls"
            ),
            "sample_input_path": _resolve_path(base_dir, None, "data/sample_inputs"),
            "processed_dir": _resolve_path(base_dir, None, "data/processed"),
            "cache_dir": _resolve_path(base_dir, None, "data/cache"),
            "output_dir": _resolve_path(base_dir, None, "data/outputs"),
            "prompt_dir": _resolve_path(base_dir, None, "app/prompts"),
            "streamlit_port": int(os.getenv("STREAMLIT_PORT", "8501")),
            "api_port": int(os.getenv("API_PORT", "8000")),
        }
        values.update(overrides)
        settings = cls(**values)
        settings.ensure_directories()
        return settings


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()
