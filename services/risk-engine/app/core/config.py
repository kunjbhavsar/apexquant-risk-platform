from __future__ import annotations

import os
from dotenv import load_dotenv

load_dotenv("../../.env")


class Settings:
    app_name: str = "ApexQuant Risk Engine"
    app_version: str = "0.1.0"

    influx_url: str | None = os.getenv("INFLUX_URL")
    influx_token: str | None = os.getenv("INFLUX_TOKEN")
    influx_org: str | None = os.getenv("INFLUX_ORG")
    influx_bucket: str | None = os.getenv("INFLUX_BUCKET", "telemetry")


settings = Settings()