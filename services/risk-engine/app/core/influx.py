from __future__ import annotations

from influxdb_client import InfluxDBClient
from app.core.config import settings


def get_influx_client() -> InfluxDBClient:
    return InfluxDBClient(
        url=settings.influx_url,
        token=settings.influx_token,
        org=settings.influx_org,
    )


def query_latest_driver_state(driver: str = "VER") -> dict | None:
    query = f'''
from(bucket: "{settings.influx_bucket}")
  |> range(start: 2023-05-28T13:00:00Z, stop: 2023-05-28T15:00:00Z)
  |> filter(fn: (r) => r._measurement == "driver_features")
  |> filter(fn: (r) => r.driver == "{driver}")
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> sort(columns: ["_time"], desc: true)
  |> limit(n: 1)
'''

    with get_influx_client() as client:
        query_api = client.query_api()
        tables = query_api.query(query)

        for table in tables:
            for record in table.records:
                values = record.values
                return {
                    "driver": values.get("driver", driver),
                    "session_id": values.get("session_id", ""),
                    "event_time": str(values.get("_time")),
                    "asset_health_score": float(values.get("asset_health_score", 0.0)),
                    "engine_stress_index": float(values.get("engine_stress_index", 0.0)),
                    "throttle_aggression_score": float(values.get("throttle_aggression_score", 0.0)),
                    "brake_intensity_score": float(values.get("brake_intensity_score", 0.0)),
                    "speed_volatility": float(values.get("speed_volatility", 0.0)),
                }

    return None