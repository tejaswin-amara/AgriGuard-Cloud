"""Simulated field sensors that post readings to the ingestion API. Standard library only.

Every value is synthetic. The server stamps source="simulated"; nothing here claims to be field data.

  python sensor_sim.py --api http://localhost:8000/api/v1 --devices devices.json --interval 10
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

SCENARIOS = ("normal", "heatwave", "drought", "humid", "offline")
RETRYABLE = {429, 500, 502, 503, 504}


@dataclass(frozen=True)
class Profile:
    device_id: str
    base_temp: float = 28.0
    base_humidity: float = 60.0
    base_soil: float = 45.0
    seed: int = 1


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def generate(p: Profile, t: datetime, scenario: str = "normal") -> dict | None:
    """One reading for time `t`; None when the scenario means the node is silent. Deterministic per (seed, t)."""
    if scenario == "offline":
        return None
    rng = random.Random(p.seed * 1_000_003 + int(t.timestamp()))
    hour = t.hour + t.minute / 60
    day = math.sin(2 * math.pi * (hour - 9) / 24)  # warmest mid-afternoon
    temp = p.base_temp + 6 * day + rng.gauss(0, 0.4)
    humidity = p.base_humidity - 15 * day + rng.gauss(0, 1.5)
    soil = (
        p.base_soil - 8 * ((hour % 24) / 24) + rng.gauss(0, 0.5)
    )  # dries through the day
    if scenario == "heatwave":
        temp = rng.uniform(39, 44)
    elif scenario == "drought":
        soil = rng.uniform(8, 16)
    elif scenario == "humid":
        humidity, temp = rng.uniform(80, 92), rng.uniform(22, 28)
    return {
        "ts": t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "soil_moisture_pct": round(_clamp(soil, 0, 100), 2),
        "temperature_c": round(_clamp(temp, -10, 60), 2),
        "humidity_pct": round(_clamp(humidity, 0, 100), 2),
    }


def backoff_delays(
    attempts: int,
    base: float = 0.5,
    cap: float = 30.0,
    rng: random.Random | None = None,
) -> list[float]:
    """Exponential backoff with full jitter."""
    r = rng or random.Random()
    return [r.uniform(0, min(cap, base * 2**i)) for i in range(attempts)]


Opener = Callable[[urllib.request.Request, float], "urllib.response.addinfourl"]


def post_batch(
    api: str,
    device_id: str,
    key: str,
    readings: list[dict],
    *,
    attempts: int = 5,
    opener: Opener | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """POST a batch; retry 429/5xx and network errors with backoff. Returns the final HTTP status (0 = network)."""
    body = json.dumps({"device_id": device_id, "readings": readings}).encode()
    req = urllib.request.Request(
        f"{api}/ingest/readings",
        data=body,
        method="POST",
        headers={"Content-Type": "application/json", "X-Device-Key": key},
    )
    open_ = opener or (lambda r, timeout: urllib.request.urlopen(r, timeout=timeout))
    status = 0
    for delay in backoff_delays(attempts):
        try:
            with open_(req, 10) as resp:
                return resp.status
        except urllib.error.HTTPError as e:
            status = e.code
            if status not in RETRYABLE:
                return status  # 401/413/422: retrying cannot help
        except (urllib.error.URLError, TimeoutError, OSError):
            status = 0
        sleep(delay)
    return status


def load_devices(path: str) -> list[tuple[Profile, str]]:
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    out = []
    for i, d in enumerate(raw):
        prof = Profile(
            device_id=d["device_id"], seed=d.get("seed", i + 1), **d.get("profile", {})
        )
        out.append((prof, d["api_key"]))
    return out


def run(args: argparse.Namespace) -> int:
    devices = load_devices(args.devices)
    buffers: dict[str, list[dict]] = {p.device_id: [] for p, _ in devices}
    worst = 0
    while True:
        now = datetime.now(UTC)
        for prof, key in devices:
            reading = generate(prof, now, args.scenario)
            if reading:
                buffers[prof.device_id].append(reading)
            if len(buffers[prof.device_id]) >= args.batch:
                status = post_batch(
                    args.api, prof.device_id, key, buffers[prof.device_id]
                )
                print(
                    json.dumps(
                        {
                            "device": prof.device_id,
                            "sent": len(buffers[prof.device_id]),
                            "status": status,
                        }
                    ),
                    flush=True,
                )
                if status == 202:
                    buffers[prof.device_id].clear()
                worst = max(worst, 0 if status == 202 else status or 599)
        if args.once:
            return 1 if worst else 0
        time.sleep(args.interval)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--api", default=os.environ.get("SIM_API_BASE", "http://localhost:8000/api/v1")
    )
    ap.add_argument(
        "--devices", default=os.environ.get("SIM_DEVICES_FILE", "devices.json")
    )
    ap.add_argument(
        "--interval",
        type=float,
        default=float(os.environ.get("SIM_INTERVAL_SECONDS", "10")),
    )
    ap.add_argument("--batch", type=int, default=int(os.environ.get("SIM_BATCH", "1")))
    ap.add_argument(
        "--scenario",
        choices=SCENARIOS,
        default=os.environ.get("SIM_SCENARIO", "normal"),
    )
    ap.add_argument(
        "--once", action="store_true", help="send one round and exit (smoke test)"
    )
    return run(ap.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
