from app.routes.analysis import router as analysis_router
from app.routes.controls import router as controls_router
from app.routes.health import router as health_router
from app.routes.search import router as search_router
from app.routes.summary import router as summary_router

__all__ = [
    "analysis_router",
    "controls_router",
    "health_router",
    "search_router",
    "summary_router",
]
