import boto3
from app.cloud.repositories.dynamodb import DynamoRepository
from app.cloud.repositories.tables import ensure_tables
from cloud_helpers import make_settings, now, reading
from moto import mock_aws


def test_ttl_enabled_and_item_shape():
    with mock_aws():
        s = make_settings(storage_backend="dynamodb")
        ensure_tables(s)
        ensure_tables(s)  # idempotent
        ttl = boto3.client("dynamodb").describe_time_to_live(
            TableName=s.ddb_table_readings
        )
        assert ttl["TimeToLiveDescription"]["AttributeName"] == "expires_at"
        repo = DynamoRepository(s)
        t = now()
        repo.put_readings([reading(t)], ttl_days=90)
        table = boto3.resource("dynamodb").Table(s.ddb_table_readings)
        item = table.get_item(
            Key={"pk": f"DEV#d1#{t:%Y-%m-%d}", "sk": f"TS#{t:%Y-%m-%dT%H:%M:%SZ}"}
        )["Item"]
        assert item["source"] == "simulated"
        assert int(item["expires_at"]) == int(t.timestamp()) + 90 * 86400
        latest = table.get_item(Key={"pk": "DEV#d1", "sk": "LATEST"})["Item"]
        assert "farm_id" not in latest  # keeps LATEST out of the farm GSI


def test_ping_false_when_table_missing():
    with mock_aws():
        assert (
            DynamoRepository(make_settings(storage_backend="dynamodb")).ping() is False
        )
