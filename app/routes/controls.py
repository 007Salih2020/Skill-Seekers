from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from app.models.control import Control

router = APIRouter(tags=["controls"])


@router.get("/controls", response_model=list[Control])
def list_controls(request: Request, framework: str | None = Query(default=None)) -> list[Control]:
    return request.app.state.container.control_loader.load_controls(framework=framework)


@router.get("/controls/{control_id}", response_model=Control)
def get_control(control_id: str, request: Request) -> Control:
    control = request.app.state.container.control_loader.get_control(control_id)
    if not control:
        raise HTTPException(status_code=404, detail=f"Control {control_id} was not found.")
    return control
