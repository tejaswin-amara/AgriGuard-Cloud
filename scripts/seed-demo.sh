#!/usr/bin/env bash
# Registers a demo farm and two devices, then writes simulator/devices.json (keys are shown once by the API).
# Usage: ADMIN_TOKEN=... scripts/seed-demo.sh https://<host>/api/v1
set -euo pipefail
API="${1:?usage: seed-demo.sh <api base url>}"
: "${ADMIN_TOKEN:?set ADMIN_TOKEN}"
OUT="$(dirname "$0")/../simulator/devices.json"

post() { curl -fsS -H "X-Admin-Token: ${ADMIN_TOKEN}" -H "Content-Type: application/json" -d "$2" "${API}$1"; }

FARM_ID="$(post /farms '{"name":"North field","crop":"rice","lat":17.4,"lon":78.4}' | python3 -c 'import sys,json; print(json.load(sys.stdin)["farm_id"])')"
python3 - "$FARM_ID" "$API" "$ADMIN_TOKEN" "$OUT" <<'PY'
import json, subprocess, sys
farm, api, token, out = sys.argv[1:5]
devices = []
for i, temp in enumerate((28, 31), start=1):
    body = json.dumps({"field": f"A{i}", "interval_seconds": 10})
    r = subprocess.run(["curl", "-fsS", "-H", f"X-Admin-Token: {token}", "-H", "Content-Type: application/json",
                        "-d", body, f"{api}/farms/{farm}/devices"], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    devices.append({"device_id": d["device_id"], "api_key": d["api_key"], "profile": {"base_temp": temp}})
json.dump(devices, open(out, "w"), indent=2)
print(f"farm {farm}: wrote {out} (git-ignored; contains device keys)")
PY
