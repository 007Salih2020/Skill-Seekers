from __future__ import annotations

from pydantic import BaseModel, Field


class Control(BaseModel):
    control_id: str
    framework: str
    title: str
    description: str
    expected_evidence: list[str] = Field(default_factory=list)
    severity: str
    remediation_guidance: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
