from __future__ import annotations

from fastapi import APIRouter

from app.models.schemas import (
    DnfRiskRequest,
    DnfRiskResponse,
    LatestStateResponse,
    PitWindowRequest,
    PitWindowResponse,
)
from app.risk.dnf import evaluate_dnf_risk
from app.risk.pit_window import evaluate_pit_window
from app.core.influx import query_latest_driver_state

router = APIRouter()


@router.get("/healthz")
def healthcheck() -> dict:
    return {"status": "ok", "service": "risk-engine"}


@router.get("/state/latest", response_model=LatestStateResponse)
def get_latest_state(driver: str = "VER") -> LatestStateResponse:
    state = query_latest_driver_state(driver)

    if state is None:
        return LatestStateResponse(
            driver=driver,
            session_id="unknown",
            event_time="unknown",
            asset_health_score=0.0,
            engine_stress_index=0.0,
            throttle_aggression_score=0.0,
            brake_intensity_score=0.0,
            speed_volatility=0.0,
        )

    return LatestStateResponse(**state)


@router.post("/risk/pit-window", response_model=PitWindowResponse)
def risk_pit_window(payload: PitWindowRequest) -> PitWindowResponse:
    return evaluate_pit_window(payload)


@router.post("/risk/dnf", response_model=DnfRiskResponse)
def risk_dnf(payload: DnfRiskRequest) -> DnfRiskResponse:
    return evaluate_dnf_risk(payload)