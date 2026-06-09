from __future__ import annotations

import pandas as pd

from app.config import Settings
from app.models.analysis import AnalysisRun, ComplianceSummary, ControlMapping
from app.services.azure_openai_service import AzureOpenAIService
from app.utils.helpers import load_prompt


class ReportingService:
    def __init__(self, settings: Settings, azure_service: AzureOpenAIService) -> None:
        self.settings = settings
        self.azure_service = azure_service

    def write_reports(self, analysis: AnalysisRun) -> None:
        self.settings.output_dir.mkdir(parents=True, exist_ok=True)
        self.settings.cache_dir.mkdir(parents=True, exist_ok=True)

        self.settings.markdown_report_path.write_text(
            self._build_markdown_report(analysis),
            encoding="utf-8",
        )
        self.settings.json_report_path.write_text(
            analysis.model_dump_json(indent=2),
            encoding="utf-8",
        )
        self.settings.analysis_cache_path.write_text(
            analysis.model_dump_json(indent=2),
            encoding="utf-8",
        )

        dataframe = pd.DataFrame(
            [
                {
                    "control_id": mapping.control_id,
                    "framework": mapping.framework,
                    "title": mapping.title,
                    "severity": mapping.severity,
                    "status": mapping.status,
                    "confidence_score": mapping.confidence_score,
                    "source_paths": " | ".join(mapping.source_paths),
                    "matched_snippets": " || ".join(mapping.matched_snippets),
                    "rationale": mapping.rationale,
                    "remediation": " | ".join(mapping.remediation),
                }
                for mapping in analysis.mappings
            ]
        )
        dataframe.to_csv(self.settings.csv_report_path, index=False)

    def build_executive_summary(
        self, summary: ComplianceSummary, mappings: list[ControlMapping]
    ) -> str:
        prompt_template = load_prompt(self.settings.prompt_dir / "executive_summary.txt")
        return self.azure_service.generate_executive_summary(
            summary=summary,
            top_findings=summary.top_missing_controls or mappings,
            prompt_template=prompt_template,
        )

    def _build_markdown_report(self, analysis: AnalysisRun) -> str:
        summary = analysis.summary
        framework_rows = "\n".join(
            f"| {framework.framework} | {framework.total_controls} | {framework.covered} | "
            f"{framework.partial} | {framework.missing} | {framework.score:.2f} |"
            for framework in summary.framework_scores
        )

        top_missing_lines = (
            "\n".join(
                f"- **{mapping.control_id}** `{mapping.status}` {mapping.rationale}"
                for mapping in summary.top_missing_controls
            )
            or "- No missing controls were identified."
        )

        remediation_prompt = load_prompt(self.settings.prompt_dir / "remediation.txt")
        priorities = remediation_prompt.format(
            missing=summary.missing,
            partial=summary.partial,
            top_missing="\n".join(
                f"- {mapping.control_id}: {'; '.join(mapping.remediation)}"
                for mapping in summary.top_missing_controls
            )
            or "- No priority remediation items.",
        )

        appendix = "\n".join(
            [
                f"### {mapping.control_id} - {mapping.title}\n"
                f"- Framework: {mapping.framework}\n"
                f"- Status: {mapping.status}\n"
                f"- Severity: {mapping.severity}\n"
                f"- Confidence: {mapping.confidence_score}\n"
                f"- Sources: {', '.join(mapping.source_paths) or 'No sources found'}\n"
                f"- Rationale: {mapping.rationale}\n"
                f"- Remediation: {'; '.join(mapping.remediation)}\n"
                f"- Evidence:\n"
                + "\n".join(f"  - {snippet}" for snippet in mapping.matched_snippets[:3])
                for mapping in analysis.mappings
            ]
        )

        return (
            f"# CONTROLBRIDGE-AI Audit Report\n\n"
            f"Generated at: {analysis.generated_at}\n\n"
            f"## Executive Summary\n\n{analysis.executive_summary}\n\n"
            f"## Overall Results\n\n"
            f"- Total controls analyzed: {summary.total_controls}\n"
            f"- Overall score: {summary.overall_score:.2f}\n"
            f"- Covered: {summary.covered}\n"
            f"- Partial: {summary.partial}\n"
            f"- Missing: {summary.missing}\n"
            f"- Severity-weighted risk: {summary.severity_weighted_risk}\n\n"
            f"## Framework Breakdown\n\n"
            f"| Framework | Total | Covered | Partial | Missing | Score |\n"
            f"| --- | ---: | ---: | ---: | ---: | ---: |\n"
            f"{framework_rows}\n\n"
            f"## Top Missing Controls\n\n{top_missing_lines}\n\n"
            f"## Risk Observations\n\n"
            f"- Missing and partial controls remain concentrated in higher-severity domains where "
            f"evidence is absent or weak.\n"
            f"- Logging and policy governance artifacts are the strongest indicators for audit "
            f"readiness in this demo repository.\n"
            f"- Controls with low-confidence matches should be validated with control owners "
            f"before they are used in an external audit package.\n\n"
            f"## Recommended Remediation Priorities\n\n{priorities}\n\n"
            f"## Appendix: Control-by-Control Mapping\n\n{appendix}\n"
        )
