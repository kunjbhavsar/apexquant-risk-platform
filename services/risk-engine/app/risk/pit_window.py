from __future__ import annotations

import random

from app.models.schemas import PitWindowRequest, PitWindowResponse


def evaluate_pit_window(payload: PitWindowRequest) -> PitWindowResponse:
    simulations = 500
    wins = 0
    net_results = []

    for _ in range(simulations):
        degradation_cost = payload.avg_degradation_per_lap * payload.laps_remaining
        random_variation = random.uniform(-1.2, 1.2)
        tyre_benefit = degradation_cost + random.uniform(0.5, 2.5)

        net_gain = (
            tyre_benefit
            - payload.pit_loss_seconds
            - payload.traffic_penalty_seconds
            + random_variation
        )

        net_results.append(net_gain)
        if net_gain > 0:
            wins += 1

    probability = wins / simulations
    expected_gain = sum(net_results) / len(net_results)

    if probability >= 0.65:
        decision = "PIT_NOW"
    elif probability >= 0.45:
        decision = "MARGINAL"
    else:
        decision = "STAY_OUT"

    return PitWindowResponse(
        driver=payload.driver,
        pit_now_probability=round(probability, 4),
        expected_net_gain_seconds=round(expected_gain, 4),
        decision=decision,
        model_version="pit-window-monte-carlo-v1",
    )