from __future__ import annotations

import json
import re

from app.config import Settings
from app.models.analysis import AnalysisRun, ControlMapping
from app.models.control import Control
from app.models.evidence import SearchResult
from app.services.azure_openai_service import AzureOpenAIService, AzureServiceError
from app.services.cache_service import CacheService
from app.services.control_loader import ControlLoader
from app.services.reporting_service import ReportingService
from app.services.scoring_service import ScoringService
from app.services.vector_service import VectorService
from app.utils.helpers import deduplicate, load_prompt, utc_now_iso


class MappingService:
    def __init__(
        self,
        settings: Settings,
        control_loader: ControlLoader,
        vector_service: VectorService,
        azure_service: AzureOpenAIService,
        cache_service: CacheService,
        scoring_service: ScoringService,
        reporting_service: ReportingService,
    ) -> None:
        self.settings = settings
        self.control_loader = control_loader
        self.vector_service = vector_service
        self.azure_service = azure_service
        self.cache_service = cache_service
        self.scoring_service = scoring_service
        self.reporting_service = reporting_service
        self.mapping_prompt = load_prompt(self.settings.prompt_dir / "control_mapping.txt")

    def run_analysis(
        self,
        frameworks: list[str] | None = None,
        force: bool = False,
        top_k: int = 4,
    ) -> AnalysisRun:
        controls = self.control_loader.load_controls()
        if frameworks:
            selected = {framework.lower() for framework in frameworks}
            controls = [control for control in controls if control.framework.lower() in selected]

        mappings = [self.analyze_control(control, top_k=top_k, force=force) for control in controls]
        summary = self.scoring_service.summarize(mappings)
        executive_summary = self.reporting_service.build_executive_summary(summary, mappings)

        analysis = AnalysisRun(
            generated_at=utc_now_iso(),
            executive_summary=executive_summary,
            mappings=mappings,
            summary=summary,
        )
        self.reporting_service.write_reports(analysis)
        return analysis

    def analyze_control(
        self, control: Control, top_k: int = 4, force: bool = False
    ) -> ControlMapping:
        cache_key = f"{control.control_id}:{top_k}"
        cached = None if force else self.cache_service.get_json("control_mapping", cache_key)
        if cached:
            return ControlMapping.model_validate(cached)

        query = "\n".join([control.title, control.description, *control.expected_evidence])
        evidence_results = self.vector_service.search(query, top_k=top_k)

        try:
            mapping = self._map_with_azure(control, evidence_results)
        except (AzureServiceError, ValueError, KeyError, json.JSONDecodeError):
            mapping = self._heuristic_map(control, evidence_results)

        self.cache_service.set_json("control_mapping", cache_key, mapping.model_dump())
        return mapping

    def load_latest_analysis(self) -> AnalysisRun | None:
        for candidate in [self.settings.analysis_cache_path, self.settings.json_report_path]:
            if candidate.exists():
                payload = json.loads(candidate.read_text(encoding="utf-8"))
                return AnalysisRun.model_validate(payload)
        return None

    def _map_with_azure(
        self, control: Control, evidence_results: list[SearchResult]
    ) -> ControlMapping:
        evidence_block = "\n\n".join(
            f"Source: {result.source_path}\nScore: {result.score}\nSnippet: {result.snippet}"
            for result in evidence_results
        )
        prompt = self.mapping_prompt.format(
            control_id=control.control_id,
            framework=control.framework,
            title=control.title,
            description=control.description,
            expected_evidence="\n".join(f"- {item}" for item in control.expected_evidence),
            remediation_guidance="\n".join(f"- {item}" for item in control.remediation_guidance),
            evidence=evidence_block or "No evidence was retrieved.",
        )
        response = self.azure_service.chat_json(
            system_prompt=(
                "You are a compliance evidence analyst. Return only JSON with "
                "status, confidence_score, matched_snippets, rationale, and remediation."
            ),
            user_prompt=prompt,
        )
        return ControlMapping(
            control_id=control.control_id,
            framework=control.framework,
            title=control.title,
            severity=control.severity,
            status=str(response["status"]).lower(),
            confidence_score=round(float(response["confidence_score"]), 2),
            matched_snippets=[str(item) for item in response.get("matched_snippets", [])][:4],
            rationale=str(response["rationale"]),
            remediation=[
                str(item) for item in response.get("remediation", control.remediation_guidance)
            ][:4],
            source_paths=deduplicate([result.source_path for result in evidence_results]),
            evidence_ids=deduplicate([result.chunk_id for result in evidence_results]),
            generated_at=utc_now_iso(),
        )

    def _heuristic_map(
        self, control: Control, evidence_results: list[SearchResult]
    ) -> ControlMapping:
        terms = self._keywords(control)
        scored_results: list[tuple[float, SearchResult]] = []
        for result in evidence_results:
            text_terms = set(re.findall(r"[a-zA-Z0-9_-]+", result.snippet.lower()))
            overlap = len(text_terms.intersection(terms))
            score = overlap / max(len(terms), 1)
            scored_results.append((score, result))

        best_score = max((score for score, _ in scored_results), default=0.0)
        average_search_score = sum(result.score for _, result in scored_results) / max(
            len(scored_results), 1
        )

        if best_score >= 0.18 and average_search_score >= 0.2:
            status = "covered"
        elif best_score >= 0.08 or average_search_score >= 0.1:
            status = "partial"
        else:
            status = "missing"

        confidence = min(0.95, round((best_score * 2.5) + (average_search_score * 0.5), 2))
        if status == "missing":
            confidence = max(confidence, 0.55)

        ordered_results = [
            result for _, result in sorted(scored_results, key=lambda item: item[0], reverse=True)
        ]
        matched_snippets = [result.snippet for result in ordered_results[:3] if result.snippet]
        source_paths = deduplicate([result.source_path for result in ordered_results[:3]])
        evidence_ids = deduplicate([result.chunk_id for result in ordered_results[:3]])

        if matched_snippets:
            coverage_text = (
                "substantially"
                if status == "covered"
                else "partially"
                if status == "partial"
                else "not"
            )
            rationale = (
                f"{status.capitalize()} based on evidence found in {', '.join(source_paths)}. "
                "Keyword overlap and semantic retrieval indicate that the control expectations "
                f"are {coverage_text} represented in the available artifacts."
            )
        else:
            rationale = (
                "No relevant evidence snippets were retrieved for this control. "
                "The current repository "
                "does not provide enough support to claim coverage."
            )

        return ControlMapping(
            control_id=control.control_id,
            framework=control.framework,
            title=control.title,
            severity=control.severity,
            status=status,
            confidence_score=confidence,
            matched_snippets=matched_snippets,
            rationale=rationale,
            remediation=control.remediation_guidance,
            source_paths=source_paths,
            evidence_ids=evidence_ids,
            generated_at=utc_now_iso(),
        )

    def _keywords(self, control: Control) -> set[str]:
        raw = " ".join([control.title, control.description, *control.expected_evidence]).lower()
        tokens = set(re.findall(r"[a-zA-Z0-9_-]+", raw))
        return {token for token in tokens if len(token) > 3}
