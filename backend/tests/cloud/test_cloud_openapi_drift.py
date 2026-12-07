"""The committed contract (docs/api/openapi.json) must match what the code serves."""

import json
from pathlib import Path

from app.cloud.main import create_app
from cloud_helpers import make_settings

CONTRACT = Path(__file__).resolve().parents[3] / "docs" / "api" / "openapi.json"


def test_committed_openapi_matches_code():
    live = create_app(make_settings()).openapi()
    committed = json.loads(CONTRACT.read_text())
    assert committed == live, (
        "API changed: run `python scripts/export_openapi.py` and review the diff"
    )
