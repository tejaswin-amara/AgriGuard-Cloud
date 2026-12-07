"""DynamoDB repository. Key design: see docs/architecture/data-model.md."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import boto3
from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import ClientError

from ..alerts import Alert
from ..models import SOURCE, StoredReading, iso, parse_iso, utcnow
from ..settings import CloudSettings


def _dec(v: float) -> Decimal:
    return Decimal(str(v))


def _day(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y-%m-%d")


def _code(e: ClientError) -> str:
    return e.response["Error"]["Code"]


def _clean(item: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in item.items():
        out[k] = (
            (int(v) if v == v.to_integral_value() else float(v))
            if isinstance(v, Decimal)
            else v
        )
    return out


class DynamoRepository:
    def __init__(self, s: CloudSettings, resource: Any = None) -> None:
        self._s = s
        self._res = resource or boto3.resource(
            "dynamodb",
            region_name=s.aws_region,
            endpoint_url=s.ddb_endpoint_url or None,
        )
        self._farms = self._res.Table(s.ddb_table_farms)
        self._readings = self._res.Table(s.ddb_table_readings)
        self._alerts = self._res.Table(s.ddb_table_alerts)

    def ping(self) -> bool:
        try:
            self._readings.load()
            return True
        except Exception:
            return False

    # ---- farms and devices
    def put_farm(self, farm: dict) -> None:
        self._farms.put_item(
            Item={
                **farm,
                "pk": f"FARM#{farm['farm_id']}",
                "sk": "META",
                "entity": "farm",
                "lat": _dec(farm["lat"]),
                "lon": _dec(farm["lon"]),
            }
        )

    def get_farm(self, farm_id: str) -> dict | None:
        item = self._farms.get_item(Key={"pk": f"FARM#{farm_id}", "sk": "META"}).get(
            "Item"
        )
        return self._public(item) if item else None

    def list_farms(self) -> list[dict]:
        rows: list[dict] = []
        kwargs: dict[str, Any] = {"FilterExpression": Attr("entity").eq("farm")}
        while True:
            page = self._farms.scan(**kwargs)
            rows += [self._public(i) for i in page["Items"]]
            if "LastEvaluatedKey" not in page:
                return rows
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]

    def put_device(self, device: dict) -> None:
        self._farms.put_item(
            Item={
                **device,
                "pk": f"DEVICE#{device['device_id']}",
                "sk": "META",
                "entity": "device",
            }
        )

    def get_device(self, device_id: str) -> dict | None:
        item = self._farms.get_item(
            Key={"pk": f"DEVICE#{device_id}", "sk": "META"}
        ).get("Item")
        return self._public(item) if item else None

    def list_devices(self, farm_id: str) -> list[dict]:
        resp = self._farms.query(
            IndexName="gsi_farm",
            KeyConditionExpression=Key("farm_id").eq(farm_id)
            & Key("pk").begins_with("DEVICE#"),
        )
        return [self._public(i) for i in resp["Items"]]

    def touch_device(self, device_id: str, ts: datetime) -> None:
        try:
            self._farms.update_item(
                Key={"pk": f"DEVICE#{device_id}", "sk": "META"},
                UpdateExpression="SET last_seen = :t",
                ConditionExpression="attribute_exists(pk) AND (attribute_not_exists(last_seen) OR last_seen < :t)",
                ExpressionAttributeValues={":t": iso(ts)},
            )
        except ClientError as e:
            if _code(e) != "ConditionalCheckFailedException":
                raise

    @staticmethod
    def _public(item: dict) -> dict:
        d = _clean(item)
        d.pop("pk", None)
        d.pop("sk", None)
        d.pop("entity", None)
        return d

    # ---- readings
    def _row(self, r: StoredReading, ttl_days: int) -> dict[str, Any]:
        received = r.received_at or utcnow()
        return {
            "pk": f"DEV#{r.device_id}#{_day(r.ts)}",
            "sk": f"TS#{iso(r.ts)}",
            "device_id": r.device_id,
            "farm_id": r.farm_id,
            "ts": iso(r.ts),
            "soil_moisture_pct": _dec(r.soil_moisture_pct),
            "temperature_c": _dec(r.temperature_c),
            "humidity_pct": _dec(r.humidity_pct),
            "source": SOURCE,
            "quality": r.quality,
            "received_at": iso(received),
            "expires_at": int(received.timestamp()) + ttl_days * 86400,
        }

    def _to_reading(self, item: dict[str, Any]) -> StoredReading:
        return StoredReading(
            device_id=item["device_id"],
            farm_id=item.get("farm_id") or item.get("farm", ""),
            ts=parse_iso(item.get("ts") or item["latest_ts"]),
            soil_moisture_pct=float(item["soil_moisture_pct"]),
            temperature_c=float(item["temperature_c"]),
            humidity_pct=float(item["humidity_pct"]),
            quality=item.get("quality", "ok"),
            source=item.get("source", SOURCE),
            received_at=parse_iso(item["received_at"])
            if item.get("received_at")
            else None,
        )

    def put_readings(self, readings: Sequence[StoredReading], ttl_days: int) -> None:
        with self._readings.batch_writer(overwrite_by_pkeys=["pk", "sk"]) as batch:
            for r in readings:
                batch.put_item(Item=self._row(r, ttl_days))
        newest: dict[str, StoredReading] = {}
        for r in readings:
            if r.device_id not in newest or newest[r.device_id].ts < r.ts:
                newest[r.device_id] = r
        for r in newest.values():
            row = self._row(r, ttl_days)
            latest = {
                "pk": f"DEV#{r.device_id}",
                "sk": "LATEST",
                "device_id": r.device_id,
                "farm": r.farm_id,  # not `farm_id`: keeps LATEST out of the farm GSI
                "latest_ts": row["ts"],
                "soil_moisture_pct": row["soil_moisture_pct"],
                "temperature_c": row["temperature_c"],
                "humidity_pct": row["humidity_pct"],
                "source": SOURCE,
                "quality": r.quality,
                "received_at": row["received_at"],
            }
            try:
                self._readings.put_item(
                    Item=latest,
                    ConditionExpression="attribute_not_exists(latest_ts) OR latest_ts <= :t",
                    ExpressionAttributeValues={":t": row["ts"]},
                )
            except ClientError as e:
                if _code(e) != "ConditionalCheckFailedException":
                    raise

    def get_latest(self, device_ids: Sequence[str]) -> list[StoredReading]:
        out: list[StoredReading] = []
        table = self._readings.name
        ids = list(device_ids)
        for i in range(0, len(ids), 100):
            keys = [{"pk": f"DEV#{d}", "sk": "LATEST"} for d in ids[i : i + 100]]
            request: dict[str, Any] = {table: {"Keys": keys}}
            for _ in range(5):
                resp = self._res.batch_get_item(RequestItems=request)
                out += [self._to_reading(it) for it in resp["Responses"].get(table, [])]
                request = resp.get("UnprocessedKeys") or {}
                if not request:
                    break
        return out

    def range(
        self, device_id: str, start: datetime, end: datetime, limit: int
    ) -> list[StoredReading]:
        out: list[StoredReading] = []
        day = start.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
        while day <= end and len(out) < limit:
            kwargs: dict[str, Any] = {
                "KeyConditionExpression": Key("pk").eq(f"DEV#{device_id}#{_day(day)}")
                & Key("sk").between(f"TS#{iso(start)}", f"TS#{iso(end)}"),
                "Limit": limit - len(out),
            }
            while len(out) < limit:
                page = self._readings.query(**kwargs)
                out += [self._to_reading(i) for i in page["Items"]]
                if "LastEvaluatedKey" not in page:
                    break
                kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
                kwargs["Limit"] = limit - len(out)
            day += timedelta(days=1)
        return out[:limit]

    def farm_range(
        self, farm_id: str, start: datetime, end: datetime, limit: int
    ) -> list[StoredReading]:
        out: list[StoredReading] = []
        kwargs: dict[str, Any] = {
            "IndexName": "gsi_farm_ts",
            "KeyConditionExpression": Key("farm_id").eq(farm_id)
            & Key("ts").between(iso(start), iso(end)),
            "Limit": limit,
        }
        while len(out) < limit:
            page = self._readings.query(**kwargs)
            out += [self._to_reading(i) for i in page["Items"]]
            if "LastEvaluatedKey" not in page:
                break
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
            kwargs["Limit"] = limit - len(out)
        return out[:limit]

    def recent(self, device_id: str, n: int, upto: datetime) -> list[StoredReading]:
        out: list[StoredReading] = []
        day = upto.astimezone(UTC)
        for _ in range(3):  # the reading day and the two previous UTC days
            if len(out) >= n:
                break
            page = self._readings.query(
                KeyConditionExpression=Key("pk").eq(f"DEV#{device_id}#{_day(day)}")
                & Key("sk").lte(f"TS#{iso(upto)}"),
                ScanIndexForward=False,
                Limit=n - len(out),
            )
            out += [self._to_reading(i) for i in page["Items"]]
            day -= timedelta(days=1)
        return sorted(out, key=lambda r: r.ts)[-n:]

    # ---- alerts
    def put_alert(self, alert: Alert) -> bool:
        try:
            self._alerts.put_item(
                Item={
                    "farm_id": alert.farm_id,
                    "sk": alert.alert_id,
                    "rule": alert.rule,
                    "severity": alert.severity,
                    "device_id": alert.device_id,
                    "message": alert.message,
                    "value": _dec(alert.value),
                    "ts": iso(alert.ts),
                    "acknowledged": False,
                    "created_at": iso(utcnow()),
                },
                ConditionExpression="attribute_not_exists(sk)",
            )
            return True
        except ClientError as e:
            if _code(e) == "ConditionalCheckFailedException":
                return False
            raise

    def list_alerts(self, farm_id: str, status: str, limit: int) -> list[dict]:
        out: list[dict] = []
        kwargs: dict[str, Any] = {
            "KeyConditionExpression": Key("farm_id").eq(farm_id),
            "ScanIndexForward": False,
        }
        if status != "all":
            kwargs["FilterExpression"] = Attr("acknowledged").eq(False)
        while len(out) < limit:
            page = self._alerts.query(**kwargs)
            for i in page["Items"]:
                d = _clean(i)
                d["alert_id"] = d.pop("sk")
                out.append(d)
            if "LastEvaluatedKey" not in page:
                break
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
        return out[:limit]

    def ack_alert(self, farm_id: str, alert_id: str) -> bool:
        try:
            self._alerts.update_item(
                Key={"farm_id": farm_id, "sk": alert_id},
                UpdateExpression="SET acknowledged = :t, acknowledged_at = :n",
                ConditionExpression="attribute_exists(sk)",
                ExpressionAttributeValues={":t": True, ":n": iso(utcnow())},
            )
            return True
        except ClientError as e:
            if _code(e) == "ConditionalCheckFailedException":
                return False
            raise
