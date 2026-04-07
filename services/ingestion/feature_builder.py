from __future__ import annotations

import json
import os
from collections import deque
from statistics import mean, pstdev
from pathlib import Path

from confluent_kafka import Consumer
from dotenv import load_dotenv
from influxdb_client import InfluxDBClient, Point, WritePrecision

ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ROOT_ENV)

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "telemetry.car")

INFLUX_URL = os.getenv("INFLUX_URL")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN")
INFLUX_ORG = os.getenv("INFLUX_ORG")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET")

WINDOW_SIZE = 25


def build_consumer() -> Consumer:
    consumer = Consumer(
        {
            "bootstrap.servers": KAFKA_BOOTSTRAP,
            "group.id": "feature-builder",
            "auto.offset.reset": "earliest",
        }
    )
    consumer.subscribe([KAFKA_TOPIC])
    return consumer


def safe_mean(values: list[float]) -> float:
    return float(mean(values)) if values else 0.0


def safe_std(values: list[float]) -> float:
    return float(pstdev(values)) if len(values) > 1 else 0.0


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(value, upper))


def compute_features(window: deque[dict]) -> dict | None:
    if len(window) < 8:
        return None

    speeds = [float(x["speed_kmh"]) for x in window]
    rpms = [float(x["rpm"]) for x in window]
    throttles = [float(x["throttle_pct"]) for x in window]
    brakes = [1.0 if x["brake"] else 0.0 for x in window]
    drs_flags = [1.0 if int(x["drs"]) > 0 else 0.0 for x in window]

    avg_speed = safe_mean(speeds)
    avg_rpm = safe_mean(rpms)
    avg_throttle = safe_mean(throttles)
    brake_rate = safe_mean(brakes)
    drs_usage_rate = safe_mean(drs_flags)

    speed_volatility = safe_std(speeds)
    rpm_volatility = safe_std(rpms)

    engine_stress_index = clamp((avg_rpm / 15000.0) * 100.0, 0.0, 100.0)

    throttle_aggression_score = clamp(
        (avg_throttle * 0.7) + (speed_volatility * 0.3),
        0.0,
        100.0,
    )

    brake_intensity_score = clamp(brake_rate * 100.0, 0.0, 100.0)

    asset_health_score = clamp(
        100.0
        - (engine_stress_index * 0.35)
        - (rpm_volatility / 120.0)
        - (brake_intensity_score * 0.15),
        0.0,
        100.0,
    )

    return {
        "avg_speed_kmh": round(avg_speed, 3),
        "avg_rpm": round(avg_rpm, 3),
        "avg_throttle_pct": round(avg_throttle, 3),
        "speed_volatility": round(speed_volatility, 3),
        "rpm_volatility": round(rpm_volatility, 3),
        "engine_stress_index": round(engine_stress_index, 3),
        "throttle_aggression_score": round(throttle_aggression_score, 3),
        "brake_intensity_score": round(brake_intensity_score, 3),
        "drs_usage_rate": round(drs_usage_rate, 3),
        "asset_health_score": round(asset_health_score, 3),
    }


def main() -> None:
    consumer = build_consumer()

    influx = InfluxDBClient(
        url=INFLUX_URL,
        token=INFLUX_TOKEN,
        org=INFLUX_ORG,
    )
    write_api = influx.write_api()

    per_driver_windows: dict[str, deque[dict]] = {}

    print("Feature Builder started...")

    try:
        while True:
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                print(f"[kafka error] {msg.error()}")
                continue

            payload = json.loads(msg.value().decode("utf-8"))
            driver = payload["driver"]

            if driver not in per_driver_windows:
                per_driver_windows[driver] = deque(maxlen=WINDOW_SIZE)

            per_driver_windows[driver].append(payload)

            features = compute_features(per_driver_windows[driver])
            if features is None:
                continue

            point = (
                Point("driver_features")
                .tag("session_id", payload["session_id"])
                .tag("driver", driver)
                .field("avg_speed_kmh", features["avg_speed_kmh"])
                .field("avg_rpm", features["avg_rpm"])
                .field("avg_throttle_pct", features["avg_throttle_pct"])
                .field("speed_volatility", features["speed_volatility"])
                .field("rpm_volatility", features["rpm_volatility"])
                .field("engine_stress_index", features["engine_stress_index"])
                .field("throttle_aggression_score", features["throttle_aggression_score"])
                .field("brake_intensity_score", features["brake_intensity_score"])
                .field("drs_usage_rate", features["drs_usage_rate"])
                .field("asset_health_score", features["asset_health_score"])
                .time(payload["event_time"], WritePrecision.NS)
            )

            write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)
            print(f"[feature] {driver} {features}")

    except KeyboardInterrupt:
        print("Stopping feature builder...")
    finally:
        consumer.close()
        influx.close()


if __name__ == "__main__":
    main()