from __future__ import annotations

from pydantic import BaseModel, Field


class PitWindowRequest(BaseModel):
    driver: str = Field(..., examples=["VER"])
    current_tyre_age: int = Field(..., ge=0, le=100)
    laps_remaining: int = Field(..., ge=1, le=100)
    pit_loss_seconds: float = Field(..., gt=0)
    avg_degradation_per_lap: float = Field(..., ge=0)
    traffic_penalty_seconds: float = Field(0.0, ge=0)


class PitWindowResponse(BaseModel):
    driver: str
    pit_now_probability: float
    expected_net_gain_seconds: float
    decision: str
    model_version: str


class DnfRiskRequest(BaseModel):
    driver: str = Field(..., examples=["VER"])
    engine_stress_index: float = Field(..., ge=0, le=100)
    rpm_volatility: float = Field(..., ge=0)
    brake_intensity_score: float = Field(..., ge=0, le=100)
    asset_health_score: float = Field(..., ge=0, le=100)


class DnfRiskResponse(BaseModel):
    driver: str
    dnf_risk_probability: float
    risk_band: str
    model_version: str


class LatestStateResponse(BaseModel):
    driver: str
    session_id: str
    event_time: str
    asset_health_score: float
    engine_stress_index: float
    throttle_aggression_score: float
    brake_intensity_score: float
    speed_volatility: float