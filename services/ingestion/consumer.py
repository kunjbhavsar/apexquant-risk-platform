from __future__ import annotations

import json
import os

from confluent_kafka import Consumer
from influxdb_client import InfluxDBClient, Point, WritePrecision
from pathlib import Path
from dotenv import load_dotenv

ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ROOT_ENV)

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "telemetry.car")

INFLUX_URL = os.getenv("INFLUX_URL")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN")
INFLUX_ORG = os.getenv("INFLUX_ORG")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET")


def build_consumer() -> Consumer:
    config = {
        "bootstrap.servers": KAFKA_BOOTSTRAP,
        "group.id": "telemetry-influx-consumer",
        "auto.offset.reset": "earliest",
    }
    consumer = Consumer(config)
    consumer.subscribe([KAFKA_TOPIC])
    return consumer


def main():
    consumer = build_consumer()

    client = InfluxDBClient(
        url=INFLUX_URL,
        token=INFLUX_TOKEN,
        org=INFLUX_ORG,
    )
    write_api = client.write_api()

    print("Consumer started...")

    try:
        while True:
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                print(f"[kafka error] {msg.error()}")
                continue

            payload = json.loads(msg.value().decode("utf-8"))

            point = (
                Point("f1_car")
                .tag("session_id", payload["session_id"])
                .tag("driver", payload["driver"])
                .field("speed_kmh", payload["speed_kmh"])
                .field("rpm", payload["rpm"])
                .field("throttle_pct", payload["throttle_pct"])
                .field("brake", payload["brake"])
                .field("gear", payload["gear"])
                .field("drs", payload["drs"])
                .field("distance_m", payload["distance_m"])
                .time(payload["event_time"], WritePrecision.NS)
            )

            write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)
            print(f"[written] {payload['driver']} {payload['event_time']}")

    except KeyboardInterrupt:
        print("Stopping consumer...")
    finally:
        consumer.close()
        client.close()


if __name__ == "__main__":
    main()