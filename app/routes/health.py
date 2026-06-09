from __future__ import annotations

from fastapi import APIRouter, Request

from app.models.analysis import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    container = request.app.state.container
    settings = container.settings
    return HealthResponse(
        status="ok",
        project_name=settings.project_name,
        environment=settings.environment,
        azure_configured=container.azure_service.is_configured(),
        use_mock_ai=settings.use_mock_ai,
        vector_index_exists=settings.vector_index_file.exists(),
        latest_report_exists=settings.json_report_path.exists(),
    )
