from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone

import fastf1
from confluent_kafka import Producer
from pathlib import Path
from dotenv import load_dotenv

ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ROOT_ENV)

BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
TOPIC = os.getenv("KAFKA_TOPIC", "telemetry.car")


def delivery_report(err, msg):
    if err is not None:
        print(f"[delivery error] {err}")
    else:
        print(f"[delivered] topic={msg.topic()} partition={msg.partition()} offset={msg.offset()}")


def build_producer() -> Producer:
    config = {
        "bootstrap.servers": BOOTSTRAP,
        "client.id": "fastf1-producer",
        "enable.idempotence": True,
        "acks": "all",
        "retries": 10,
        "linger.ms": 10,
    }
    return Producer(config)


def main():
    CACHE_DIR = Path(__file__).resolve().parent / ".fastf1-cache"
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    fastf1.Cache.enable_cache(str(CACHE_DIR))

    year = int(os.getenv("F1_YEAR", "2023"))
    event = os.getenv("F1_EVENT", "Monaco")
    session_code = os.getenv("F1_SESSION", "R")
    driver = os.getenv("F1_DRIVER", "VER")

    print(f"Loading session: {year} {event} {session_code} driver={driver}")
    session = fastf1.get_session(year, event, session_code)
    session.load()

    laps = session.laps.pick_drivers(driver)
    lap = laps.pick_fastest()
    telemetry = lap.get_car_data().add_distance()

    producer = build_producer()
    session_id = f"{year}:{event}:{session_code}"
    key = f"{session_id}:{driver}"

    prev_time = None

    for row in telemetry.itertuples(index=False):
        event_time = getattr(row, "Date", None)
        if event_time is None:
            event_time = datetime.now(timezone.utc)

        if prev_time is not None:
            delta = (event_time - prev_time).total_seconds()
            if 0 < delta < 0.5:
                time.sleep(delta)
        prev_time = event_time

        payload = {
            "session_id": session_id,
            "driver": driver,
            "event_time": event_time.isoformat(),
            "speed_kmh": float(getattr(row, "Speed", 0.0)),
            "rpm": float(getattr(row, "RPM", 0.0)),
            "throttle_pct": float(getattr(row, "Throttle", 0.0)),
            "brake": bool(getattr(row, "Brake", False)),
            "gear": int(getattr(row, "nGear", 0)),
            "drs": int(getattr(row, "DRS", 0)),
            "distance_m": float(getattr(row, "Distance", 0.0)),
        }

        producer.produce(
            TOPIC,
            key=key.encode("utf-8"),
            value=json.dumps(payload).encode("utf-8"),
            on_delivery=delivery_report,
        )
        producer.poll(0)

    producer.flush()
    print("Replay complete.")


if __name__ == "__main__":
    main()