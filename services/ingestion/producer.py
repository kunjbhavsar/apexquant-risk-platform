from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import fastf1
from confluent_kafka import Producer
from dotenv import load_dotenv

ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ROOT_ENV)


BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
TOPIC = os.getenv("KAFKA_TOPIC", "telemetry.car")


def delivery_report(err, msg) -> None:
    if err is not None:
        print(f"[delivery error] {err}")
    else:
        print(
            f"[delivered] topic={msg.topic()} partition={msg.partition()} offset={msg.offset()}"
        )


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


def parse_drivers() -> list[str]:
    drivers_env = os.getenv("F1_DRIVERS", "").strip()
    if drivers_env:
        return [d.strip().upper() for d in drivers_env.split(",") if d.strip()]

    fallback = os.getenv("F1_DRIVER", "VER").strip().upper()
    return [fallback]


def load_driver_telemetry(session, driver: str) -> list[dict]:
    laps = session.laps.pick_drivers(driver)

    if laps.empty:
        print(f"[warn] no laps found for driver {driver}")
        return []

    fastest_lap = laps.pick_fastest()
    if fastest_lap is None:
        print(f"[warn] no fastest lap available for driver {driver}")
        return []

    telemetry = fastest_lap.get_car_data().add_distance()

    rows: list[dict] = []
    for row in telemetry.itertuples(index=False):
        event_time = getattr(row, "Date", None)
        if event_time is None:
            event_time = datetime.now(timezone.utc)

        rows.append(
            {
                "driver": driver,
                "event_time": event_time,
                "speed_kmh": float(getattr(row, "Speed", 0.0)),
                "rpm": float(getattr(row, "RPM", 0.0)),
                "throttle_pct": float(getattr(row, "Throttle", 0.0)),
                "brake": bool(getattr(row, "Brake", False)),
                "gear": int(getattr(row, "nGear", 0)),
                "drs": int(getattr(row, "DRS", 0)),
                "distance_m": float(getattr(row, "Distance", 0.0)),
            }
        )

    print(f"[loaded] driver={driver} rows={len(rows)}")
    return rows


def main() -> None:
    cache_dir = Path(__file__).resolve().parent / ".fastf1-cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    fastf1.Cache.enable_cache(str(cache_dir))

    year = int(os.getenv("F1_YEAR", "2023"))
    event = os.getenv("F1_EVENT", "Monaco")
    session_code = os.getenv("F1_SESSION", "R")
    drivers = parse_drivers()

    print(f"Loading session: {year} {event} {session_code} drivers={drivers}")
    session = fastf1.get_session(year, event, session_code)
    session.load()

    session_id = f"{year}:{event}:{session_code}"
    producer = build_producer()

    all_events: list[dict] = []
    for driver in drivers:
        driver_rows = load_driver_telemetry(session, driver)
        for row in driver_rows:
            row["session_id"] = session_id
        all_events.extend(driver_rows)

    if not all_events:
        print("[error] no telemetry events loaded")
        return

    all_events.sort(key=lambda x: x["event_time"])

    print(f"[info] publishing {len(all_events)} combined telemetry events")

    previous_time = None

    for event_row in all_events:
        event_time = event_row["event_time"]

        if previous_time is not None:
            delta = (event_time - previous_time).total_seconds()
            if 0 < delta < 0.5:
                time.sleep(delta)

        previous_time = event_time

        payload = {
            "session_id": event_row["session_id"],
            "driver": event_row["driver"],
            "event_time": event_time.isoformat(),
            "speed_kmh": event_row["speed_kmh"],
            "rpm": event_row["rpm"],
            "throttle_pct": event_row["throttle_pct"],
            "brake": event_row["brake"],
            "gear": event_row["gear"],
            "drs": event_row["drs"],
            "distance_m": event_row["distance_m"],
        }

        key = f"{session_id}:{event_row['driver']}"

        producer.produce(
            TOPIC,
            key=key.encode("utf-8"),
            value=json.dumps(payload).encode("utf-8"),
            on_delivery=delivery_report,
        )
        producer.poll(0)

    producer.flush()
    print("[done] multi-driver replay complete")


if __name__ == "__main__":
    main()