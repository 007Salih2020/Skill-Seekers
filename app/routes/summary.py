from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.models.analysis import ComplianceSummary

router = APIRouter(tags=["summary"])


@router.get("/summary", response_model=ComplianceSummary)
def summary(request: Request) -> ComplianceSummary:
    analysis = request.app.state.container.mapping_service.load_latest_analysis()
    if not analysis:
        raise HTTPException(status_code=404, detail="No analysis summary is available yet.")
    return analysis.summary
