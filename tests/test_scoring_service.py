from app.models.analysis import ControlMapping
from app.services.scoring_service import ScoringService


def test_scoring_service_summarizes_mappings() -> None:
    service = ScoringService()
    mappings = [
        ControlMapping(
            control_id="ISO-1",
            framework="ISO 27001",
            title="Logging",
            severity="Critical",
            status="covered",
            confidence_score=0.91,
            matched_snippets=["log analytics"],
            rationale="covered",
            remediation=["none"],
            source_paths=["/tmp/logging.md"],
            evidence_ids=["chunk-1"],
            generated_at="2026-04-10T00:00:00+00:00",
        ),
        ControlMapping(
            control_id="ISO-2",
            framework="ISO 27001",
            title="AI Policy",
            severity="High",
            status="partial",
            confidence_score=0.73,
            matched_snippets=["policy review"],
            rationale="partial",
            remediation=["add owner"],
            source_paths=["/tmp/ai.md"],
            evidence_ids=["chunk-2"],
            generated_at="2026-04-10T00:00:00+00:00",
        ),
    ]

    summary = service.summarize(mappings)
    assert summary.total_controls == 2
    assert summary.covered == 1
    assert summary.partial == 1
    assert summary.missing == 0
    assert summary.overall_score > 70
