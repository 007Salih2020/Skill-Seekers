from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from app.models.evidence import SearchResult

router = APIRouter(tags=["search"])


@router.get("/search", response_model=list[SearchResult])
def search(
    request: Request,
    query: str = Query(..., min_length=2),
    top_k: int = Query(default=5, ge=1, le=20),
) -> list[SearchResult]:
    try:
        return request.app.state.container.vector_service.search(query, top_k=top_k)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
