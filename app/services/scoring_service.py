from __future__ import annotations

from app.models.analysis import ComplianceSummary, ControlMapping, FrameworkScore


class ScoringService:
    severity_weights = {
        "critical": 5.0,
        "high": 4.0,
        "medium": 2.5,
        "low": 1.0,
    }
    status_scores = {"covered": 1.0, "partial": 0.5, "missing": 0.0}

    def summarize(self, mappings: list[ControlMapping]) -> ComplianceSummary:
        if not mappings:
            return ComplianceSummary(
                overall_score=0.0,
                total_controls=0,
                covered=0,
                partial=0,
                missing=0,
                severity_weighted_risk=0.0,
                status_breakdown={"covered": 0, "partial": 0, "missing": 0},
                framework_scores=[],
                top_missing_controls=[],
            )

        total_weight = 0.0
        achieved_weight = 0.0
        residual_risk = 0.0
        status_breakdown = {"covered": 0, "partial": 0, "missing": 0}
        framework_map: dict[str, list[ControlMapping]] = {}

        for mapping in mappings:
            weight = self.severity_weights.get(mapping.severity.lower(), 1.0)
            status_score = self.status_scores.get(mapping.status, 0.0)
            total_weight += weight
            achieved_weight += weight * status_score
            residual_risk += weight * (1.0 - status_score)
            status_breakdown[mapping.status] = status_breakdown.get(mapping.status, 0) + 1
            framework_map.setdefault(mapping.framework, []).append(mapping)

        framework_scores = [
            self._framework_score(framework, items)
            for framework, items in sorted(framework_map.items())
        ]

        top_missing = sorted(
            [mapping for mapping in mappings if mapping.status != "covered"],
            key=lambda item: (
                -self.severity_weights.get(item.severity.lower(), 1.0),
                item.confidence_score,
            ),
        )[:5]

        return ComplianceSummary(
            overall_score=round((achieved_weight / total_weight) * 100, 2),
            total_controls=len(mappings),
            covered=status_breakdown.get("covered", 0),
            partial=status_breakdown.get("partial", 0),
            missing=status_breakdown.get("missing", 0),
            severity_weighted_risk=round(residual_risk, 2),
            status_breakdown=status_breakdown,
            framework_scores=framework_scores,
            top_missing_controls=top_missing,
        )

    def _framework_score(self, framework: str, mappings: list[ControlMapping]) -> FrameworkScore:
        total_weight = 0.0
        achieved_weight = 0.0
        residual_risk = 0.0
        covered = partial = missing = 0
        for mapping in mappings:
            weight = self.severity_weights.get(mapping.severity.lower(), 1.0)
            status_score = self.status_scores.get(mapping.status, 0.0)
            total_weight += weight
            achieved_weight += weight * status_score
            residual_risk += weight * (1.0 - status_score)
            if mapping.status == "covered":
                covered += 1
            elif mapping.status == "partial":
                partial += 1
            else:
                missing += 1

        return FrameworkScore(
            framework=framework,
            total_controls=len(mappings),
            covered=covered,
            partial=partial,
            missing=missing,
            score=round((achieved_weight / total_weight) * 100, 2) if total_weight else 0.0,
            weighted_risk=round(residual_risk, 2),
        )
