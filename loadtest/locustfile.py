"""Load profile: 70% ingest batches, 25% latest, 5% range queries (docs/cdis/05-TEST-PLAN.md).

  LOAD_DEVICES_FILE=simulator/devices.json LOAD_FARM_ID=<farm id> \
    locust -f loadtest/locustfile.py --host https://<public-url> -u 200 -r 5 -t 10m

Run it from a load generator in the same region, not from a home network. Devices come from the file that
`scripts/seed-demo.sh` writes; register more devices for a higher rate (each device is limited to 120 requests
per minute per instance).
"""

import json
import os
import random
from datetime import UTC, datetime

from locust import HttpUser, between, task

with open(os.environ.get("LOAD_DEVICES_FILE", "simulator/devices.json"), encoding="utf-8") as _f:
    DEVICES = json.load(_f)
FARM_ID = os.environ.get("LOAD_FARM_ID", "")
API = "/api/v1"


def reading() -> dict:
    return {
        "ts": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "soil_moisture_pct": round(random.uniform(25, 60), 1),
        "temperature_c": round(random.uniform(22, 36), 1),
        "humidity_pct": round(random.uniform(40, 75), 1),
    }


class Device(HttpUser):
    weight = 7
    wait_time = between(1, 3)

    def on_start(self) -> None:
        self.dev = random.choice(DEVICES)

    @task
    def ingest(self) -> None:
        body = {"device_id": self.dev["device_id"], "readings": [reading() for _ in range(5)]}
        with self.client.post(
            f"{API}/ingest/readings",
            json=body,
            headers={"X-Device-Key": self.dev["api_key"]},
            name="POST /ingest/readings",
            catch_response=True,
        ) as r:
            if r.status_code == 429:
                r.success()  # the per-device rate limit working as designed is not a failure
            elif r.status_code != 202:
                r.failure(f"status {r.status_code}")


class Dashboard(HttpUser):
    weight = 3
    wait_time = between(2, 6)

    @task(5)
    def latest(self) -> None:
        self.client.get(f"{API}/farms/{FARM_ID}/latest", name="GET /farms/{id}/latest")

    @task(1)
    def trends(self) -> None:
        self.client.get(f"{API}/farms/{FARM_ID}/readings?interval=5m", name="GET /farms/{id}/readings")
