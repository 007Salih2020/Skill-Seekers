from __future__ import annotations

import subprocess
from pathlib import Path

from app.config import Settings
from app.models.evidence import (
    CombinedEvidence,
    EvidenceDocument,
    IngestionItemResult,
    IngestionSummary,
)
from app.utils.files import SUPPORTED_FILE_EXTENSIONS, list_supported_files, read_document_text
from app.utils.helpers import slugify, utc_now_iso
from app.utils.logger import get_logger


class IngestionService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.logger = get_logger(__name__)

    def ingest(
        self,
        input_dir: str | Path,
        output_dir: str | Path | None = None,
        timeout_seconds: int = 60,
    ) -> IngestionSummary:
        source_root = Path(input_dir).resolve()
        target_root = Path(output_dir).resolve() if output_dir else self.settings.processed_dir
        target_root.mkdir(parents=True, exist_ok=True)

        documents: list[EvidenceDocument] = []
        items: list[IngestionItemResult] = []
        used_skill_seekers = False
        fallback_count = 0

        for target in self._discover_targets(source_root):
            skill_seekers_docs, item_result = self._run_skill_seekers(
                target, target_root, timeout_seconds
            )
            if skill_seekers_docs:
                documents.extend(skill_seekers_docs)
                used_skill_seekers = True
                items.append(item_result)
                continue

            fallback_docs, fallback_result = self._fallback_extract(target)
            documents.extend(fallback_docs)
            items.append(fallback_result)
            fallback_count += 1

        summary = IngestionSummary(
            generated_at=utc_now_iso(),
            input_path=str(source_root),
            output_path=str(target_root),
            processed_count=sum(1 for item in items if item.status == "processed"),
            failed_count=sum(1 for item in items if item.status != "processed"),
            used_skill_seekers=used_skill_seekers,
            fallback_count=fallback_count,
            items=items,
        )

        combined = CombinedEvidence(generated_at=summary.generated_at, documents=documents)
        self.settings.combined_evidence_path.write_text(
            combined.model_dump_json(indent=2),
            encoding="utf-8",
        )
        self.settings.ingestion_summary_path.write_text(
            summary.model_dump_json(indent=2),
            encoding="utf-8",
        )
        return summary

    def _discover_targets(self, input_dir: Path) -> list[Path]:
        if input_dir.is_file():
            return [input_dir]

        targets = [path for path in sorted(input_dir.iterdir()) if not path.name.startswith(".")]
        if not targets:
            raise FileNotFoundError(f"No files or folders were found under {input_dir}")
        return targets

    def _run_skill_seekers(
        self, target: Path, output_dir: Path, timeout_seconds: int
    ) -> tuple[list[EvidenceDocument], IngestionItemResult]:
        command = [
            self.settings.skill_seekers_cmd,
            "create",
            str(target),
            "--output",
            str(output_dir),
        ]
        self.logger.info("Running Skill Seekers command: %s", " ".join(command))

        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                check=False,
                text=True,
                timeout=timeout_seconds,
            )
        except FileNotFoundError:
            return [], IngestionItemResult(
                input_path=str(target),
                status="failed",
                extracted_with="skill-seekers",
                message="Skill Seekers executable not found. Falling back to local extraction.",
                failure_reason="missing_executable",
            )
        except subprocess.TimeoutExpired:
            return [], IngestionItemResult(
                input_path=str(target),
                status="failed",
                extracted_with="skill-seekers",
                message=(
                    f"Skill Seekers timed out after {timeout_seconds} seconds. "
                    "Falling back to local extraction."
                ),
                failure_reason="timeout",
            )

        if completed.returncode != 0:
            return [], IngestionItemResult(
                input_path=str(target),
                status="failed",
                extracted_with="skill-seekers",
                message=(
                    f"Skill Seekers returned code {completed.returncode}. "
                    "Falling back to local extraction."
                ),
                failure_reason=completed.stderr.strip()
                or completed.stdout.strip()
                or "unknown_error",
            )

        documents = self._collect_skill_seekers_output(target, output_dir)
        if not documents:
            return [], IngestionItemResult(
                input_path=str(target),
                status="failed",
                extracted_with="skill-seekers",
                message="Skill Seekers completed but no markdown outputs were discovered.",
                failure_reason="no_outputs_detected",
            )

        return documents, IngestionItemResult(
            input_path=str(target),
            status="processed",
            extracted_with="skill-seekers",
            message="Skill Seekers extraction completed successfully.",
            output_path=str(output_dir),
        )

    def _collect_skill_seekers_output(
        self, target: Path, output_dir: Path
    ) -> list[EvidenceDocument]:
        candidates = [
            output_dir / f"{target.stem}_data",
            output_dir / target.stem,
            output_dir / target.name,
            output_dir / slugify(target.stem),
        ]

        documents: list[EvidenceDocument] = []
        for candidate in candidates:
            if not candidate.exists():
                continue

            markdown_sources: list[Path] = []
            skill_md = candidate / "SKILL.md"
            if skill_md.exists():
                markdown_sources.append(skill_md)
            references_dir = candidate / "references"
            if references_dir.exists():
                markdown_sources.extend(sorted(references_dir.rglob("*.md")))
            markdown_sources.extend(
                sorted(
                    path
                    for path in candidate.rglob("*.md")
                    if path not in markdown_sources and "references" not in path.parts
                )
            )

            if not markdown_sources:
                continue

            combined_text = "\n\n".join(
                "## Source: "
                f"{path.relative_to(candidate)}\n"
                f"{path.read_text(encoding='utf-8', errors='ignore')}"
                for path in markdown_sources
            )
            documents.append(
                EvidenceDocument(
                    evidence_id=f"skill-seekers-{slugify(target.stem)}",
                    title=f"Skill Seekers Evidence Bundle: {target.name}",
                    source_path=str(target),
                    source_type="skill-seekers-bundle",
                    content=combined_text,
                    extracted_with="skill-seekers",
                    metadata={
                        "target_name": target.name,
                        "merged_files": [str(path) for path in markdown_sources],
                    },
                )
            )
        return documents

    def _fallback_extract(self, target: Path) -> tuple[list[EvidenceDocument], IngestionItemResult]:
        if target.is_dir():
            source_files = list_supported_files(target)
        else:
            source_files = [target] if target.suffix.lower() in SUPPORTED_FILE_EXTENSIONS else []

        documents: list[EvidenceDocument] = []
        for source_file in source_files:
            try:
                content = read_document_text(source_file)
            except Exception as exc:
                self.logger.warning("Skipping unreadable file %s: %s", source_file, exc)
                continue
            if not content.strip():
                continue
            try:
                relative_source = source_file.relative_to(self.settings.base_dir).as_posix()
            except ValueError:
                relative_source = source_file.name
            documents.append(
                EvidenceDocument(
                    evidence_id=f"local-{slugify(relative_source)}",
                    title=source_file.name,
                    source_path=str(source_file),
                    source_type=source_file.suffix.lower().lstrip(".") or "file",
                    content=content,
                    extracted_with="local-fallback",
                    metadata={"size_bytes": source_file.stat().st_size},
                )
            )

        if not documents:
            return [], IngestionItemResult(
                input_path=str(target),
                status="failed",
                extracted_with="local-fallback",
                message="No supported evidence files were found for fallback extraction.",
                failure_reason="no_supported_files",
            )

        return documents, IngestionItemResult(
            input_path=str(target),
            status="processed",
            extracted_with="local-fallback",
            message="Local fallback extraction completed.",
            output_path=str(self.settings.combined_evidence_path),
        )
