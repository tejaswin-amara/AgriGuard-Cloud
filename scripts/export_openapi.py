"""Write docs/api/openapi.json from the running code. Run from the repo root."""

import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))

from app.cloud.main import create_app
from app.cloud.settings import CloudSettings

app = create_app(
    CloudSettings(storage_backend="memory", admin_token="x", log_format="text")
)
out = root / "docs" / "api" / "openapi.json"
out.write_text(json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n")
print(f"wrote {out}")
