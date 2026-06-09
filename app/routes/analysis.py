from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

from app.models.analysis import AnalysisRun, AnalyzeRequest, IngestRequest, LatestReportResponse
from app.models.evidence import IngestionSummary

router = APIRouter(tags=["analysis"])


@router.post("/ingest", response_model=IngestionSummary)
def ingest(request_model: IngestRequest, request: Request) -> IngestionSummary:
    container = request.app.state.container
    input_path = (
        Path(request_model.input_path).resolve()
        if request_model.input_path
        else container.settings.sample_input_path
    )
    output_path = (
        Path(request_model.output_path).resolve()
        if request_model.output_path
        else container.settings.processed_dir
    )
    return container.ingestion_service.ingest(
        input_dir=input_path,
        output_dir=output_path,
        timeout_seconds=request_model.timeout_seconds,
    )


@router.post("/analyze", response_model=AnalysisRun)
def analyze(request_model: AnalyzeRequest, request: Request) -> AnalysisRun:
    container = request.app.state.container
    settings = container.settings

    if request_model.run_ingestion_if_needed and not settings.combined_evidence_path.exists():
        container.ingestion_service.ingest(settings.sample_input_path, settings.processed_dir)
    if request_model.rebuild_vector_if_needed and not settings.vector_index_file.exists():
        container.vector_service.build_index()

    try:
        return container.mapping_service.run_analysis(
            frameworks=request_model.frameworks,
            force=request_model.force,
            top_k=request_model.top_k,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/reports/latest", response_model=LatestReportResponse)
def latest_report(request: Request) -> LatestReportResponse:
    container = request.app.state.container
    analysis = container.mapping_service.load_latest_analysis()
    if not analysis:
        raise HTTPException(status_code=404, detail="No analysis report is available yet.")
    markdown_report = (
        container.settings.markdown_report_path.read_text(encoding="utf-8")
        if container.settings.markdown_report_path.exists()
        else ""
    )
    return LatestReportResponse(
        generated_at=analysis.generated_at,
        executive_summary=analysis.executive_summary,
        markdown_report=markdown_report,
        json_report_path=str(container.settings.json_report_path),
        csv_report_path=str(container.settings.csv_report_path),
    )
