from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class EvidenceDocument(BaseModel):
    evidence_id: str
    title: str
    source_path: str
    source_type: str
    content: str
    extracted_with: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvidenceChunk(BaseModel):
    chunk_id: str
    evidence_id: str
    source_path: str
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class SearchResult(BaseModel):
    chunk_id: str
    source_path: str
    snippet: str
    score: float
    metadata: dict[str, Any] = Field(default_factory=dict)


class IngestionItemResult(BaseModel):
    input_path: str
    status: str
    extracted_with: str
    message: str
    output_path: str | None = None
    failure_reason: str | None = None


class IngestionSummary(BaseModel):
    generated_at: str
    input_path: str
    output_path: str
    processed_count: int
    failed_count: int
    used_skill_seekers: bool
    fallback_count: int
    items: list[IngestionItemResult] = Field(default_factory=list)


class CombinedEvidence(BaseModel):
    generated_at: str
    documents: list[EvidenceDocument] = Field(default_factory=list)
