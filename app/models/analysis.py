from __future__ import annotations

from pydantic import BaseModel, Field


class ControlMapping(BaseModel):
    control_id: str
    framework: str
    title: str
    severity: str
    status: str
    confidence_score: float
    matched_snippets: list[str] = Field(default_factory=list)
    rationale: str
    remediation: list[str] = Field(default_factory=list)
    source_paths: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    generated_at: str


class FrameworkScore(BaseModel):
    framework: str
    total_controls: int
    covered: int
    partial: int
    missing: int
    score: float
    weighted_risk: float


class ComplianceSummary(BaseModel):
    overall_score: float
    total_controls: int
    covered: int
    partial: int
    missing: int
    severity_weighted_risk: float
    status_breakdown: dict[str, int] = Field(default_factory=dict)
    framework_scores: list[FrameworkScore] = Field(default_factory=list)
    top_missing_controls: list[ControlMapping] = Field(default_factory=list)


class AnalysisRun(BaseModel):
    generated_at: str
    executive_summary: str
    mappings: list[ControlMapping] = Field(default_factory=list)
    summary: ComplianceSummary


class IngestRequest(BaseModel):
    input_path: str | None = None
    output_path: str | None = None
    timeout_seconds: int = 60


class AnalyzeRequest(BaseModel):
    frameworks: list[str] | None = None
    force: bool = False
    top_k: int = 4
    run_ingestion_if_needed: bool = True
    rebuild_vector_if_needed: bool = True


class LatestReportResponse(BaseModel):
    generated_at: str
    executive_summary: str
    markdown_report: str
    json_report_path: str
    csv_report_path: str


class HealthResponse(BaseModel):
    status: str
    project_name: str
    environment: str
    azure_configured: bool
    use_mock_ai: bool
    vector_index_exists: bool
    latest_report_exists: bool
