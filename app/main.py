from __future__ import annotations

from fastapi import FastAPI

from app.config import get_settings
from app.routes.analysis import router as analysis_router
from app.routes.controls import router as controls_router
from app.routes.health import router as health_router
from app.routes.search import router as search_router
from app.routes.summary import router as summary_router
from app.services import build_service_container
from app.utils.logger import configure_logging

logger = configure_logging()
settings = get_settings()
container = build_service_container(settings)

app = FastAPI(
    title=settings.project_name,
    version="0.1.0",
    description="AI-powered DevSecOps compliance evidence copilot",
)

app.state.container = container

app.include_router(health_router)
app.include_router(controls_router)
app.include_router(analysis_router)
app.include_router(summary_router)
app.include_router(search_router)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "project": settings.project_name,
        "message": "See /docs for the API surface and /health for runtime status.",
    }
