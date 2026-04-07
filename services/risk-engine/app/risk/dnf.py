from __future__ import annotations

from app.models.schemas import DnfRiskRequest, DnfRiskResponse


def evaluate_dnf_risk(payload: DnfRiskRequest) -> DnfRiskResponse:
    score = 0.0

    score += payload.engine_stress_index * 0.35
    score += min(payload.rpm_volatility / 2.0, 100.0) * 0.20
    score += payload.brake_intensity_score * 0.15
    score += (100.0 - payload.asset_health_score) * 0.30

    probability = max(0.0, min(score / 100.0, 1.0))

    if probability >= 0.70:
        band = "HIGH"
    elif probability >= 0.40:
        band = "MEDIUM"
    else:
        band = "LOW"

    return DnfRiskResponse(
        driver=payload.driver,
        dnf_risk_probability=round(probability, 4),
        risk_band=band,
        model_version="dnf-baseline-risk-v1",
    )