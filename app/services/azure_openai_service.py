from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Sequence
from typing import Any

from openai import AzureOpenAI

from app.config import Settings
from app.models.analysis import ComplianceSummary, ControlMapping
from app.utils.helpers import extract_json_object
from app.utils.logger import get_logger


class AzureServiceError(RuntimeError):
    pass


class AzureOpenAIService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.logger = get_logger(__name__)
        self.client: AzureOpenAI | None = None
        if settings.azure_configured:
            self.client = AzureOpenAI(
                api_key=settings.azure_openai_api_key,
                azure_endpoint=settings.azure_openai_endpoint,
                api_version=settings.azure_openai_api_version,
            )

    def is_configured(self) -> bool:
        return self.client is not None

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []

        if self.client is None:
            return [self._local_embedding(text) for text in texts]

        try:
            response = self.client.embeddings.create(
                model=self.settings.embedding_deployment,
                input=list(texts),
            )
            return [list(item.embedding) for item in response.data]
        except Exception as exc:  # pragma: no cover - network path
            if self.settings.use_mock_ai:
                self.logger.warning("Azure embeddings unavailable, using local fallback: %s", exc)
                return [self._local_embedding(text) for text in texts]
            raise AzureServiceError(f"Azure embeddings request failed: {exc}") from exc

    def chat_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if self.client is None:
            raise AzureServiceError("Azure OpenAI chat is not configured.")

        try:
            response = self.client.chat.completions.create(
                model=self.settings.azure_openai_deployment,
                temperature=0.1,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except Exception as exc:  # pragma: no cover - network path
            raise AzureServiceError(f"Azure chat completion failed: {exc}") from exc

        content = response.choices[0].message.content or "{}"
        return extract_json_object(content)

    def generate_executive_summary(
        self,
        summary: ComplianceSummary,
        top_findings: list[ControlMapping],
        prompt_template: str,
    ) -> str:
        if self.client is None:
            return self._local_executive_summary(summary, top_findings)

        finding_text = "\n".join(
            f"- {finding.control_id} | {finding.status} | {finding.rationale}"
            for finding in top_findings[:5]
        )
        user_prompt = prompt_template.format(
            overall_score=summary.overall_score,
            total_controls=summary.total_controls,
            covered=summary.covered,
            partial=summary.partial,
            missing=summary.missing,
            top_findings=finding_text or "- No priority findings were generated.",
        )

        try:
            response = self.client.chat.completions.create(
                model=self.settings.azure_openai_deployment,
                temperature=0.2,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Write concise executive summaries for security and compliance leaders."
                        ),
                    },
                    {"role": "user", "content": user_prompt},
                ],
            )
            return response.choices[0].message.content or self._local_executive_summary(
                summary, top_findings
            )
        except Exception as exc:  # pragma: no cover - network path
            if self.settings.use_mock_ai:
                self.logger.warning("Azure summary generation unavailable, using fallback: %s", exc)
                return self._local_executive_summary(summary, top_findings)
            raise AzureServiceError(f"Azure executive summary generation failed: {exc}") from exc

    def _local_embedding(self, text: str, dimensions: int = 384) -> list[float]:
        vector = [0.0] * dimensions
        tokens = re.findall(r"[a-zA-Z0-9_-]+", text.lower())
        if not tokens:
            return vector

        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            for offset in range(0, 6, 2):
                bucket = int.from_bytes(digest[offset : offset + 2], "big") % dimensions
                sign = -1.0 if digest[offset] % 2 else 1.0
                vector[bucket] += sign * (1.0 + digest[offset + 1] / 255.0)

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [value / norm for value in vector]

    def _local_executive_summary(
        self, summary: ComplianceSummary, top_findings: list[ControlMapping]
    ) -> str:
        top_ids = (
            ", ".join(finding.control_id for finding in top_findings[:3]) or "no critical gaps"
        )
        return (
            f"CONTROLBRIDGE-AI analyzed {summary.total_controls} controls and produced an overall "
            f"score of {summary.overall_score:.1f}. Covered controls: {summary.covered}, partial "
            f"controls: {summary.partial}, missing controls: {summary.missing}. Priority attention "
            f"should focus on {top_ids}, where remediation will most reduce compliance risk."
        )
