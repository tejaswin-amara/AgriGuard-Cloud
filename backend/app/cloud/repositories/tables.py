"""DynamoDB table definitions, shared by tests, local setup and (mirrored by) infra/tofu/data.tf."""

from __future__ import annotations

from typing import Any

import boto3
from botocore.exceptions import ClientError

from ..settings import CloudSettings


def table_specs(s: CloudSettings) -> list[dict[str, Any]]:
    def attr(n: str) -> dict[str, str]:
        return {"AttributeName": n, "AttributeType": "S"}

    return [
        {
            "TableName": s.ddb_table_farms,
            "KeySchema": [
                {"AttributeName": "pk", "KeyType": "HASH"},
                {"AttributeName": "sk", "KeyType": "RANGE"},
            ],
            "AttributeDefinitions": [attr("pk"), attr("sk"), attr("farm_id")],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "gsi_farm",
                    "KeySchema": [
                        {"AttributeName": "farm_id", "KeyType": "HASH"},
                        {"AttributeName": "pk", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                }
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
        {
            "TableName": s.ddb_table_readings,
            "KeySchema": [
                {"AttributeName": "pk", "KeyType": "HASH"},
                {"AttributeName": "sk", "KeyType": "RANGE"},
            ],
            "AttributeDefinitions": [
                attr("pk"),
                attr("sk"),
                attr("farm_id"),
                attr("ts"),
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "gsi_farm_ts",
                    "KeySchema": [
                        {"AttributeName": "farm_id", "KeyType": "HASH"},
                        {"AttributeName": "ts", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                }
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
        {
            "TableName": s.ddb_table_alerts,
            "KeySchema": [
                {"AttributeName": "farm_id", "KeyType": "HASH"},
                {"AttributeName": "sk", "KeyType": "RANGE"},
            ],
            "AttributeDefinitions": [attr("farm_id"), attr("sk")],
            "BillingMode": "PAY_PER_REQUEST",
        },
    ]


def ensure_tables(s: CloudSettings, client: Any = None) -> None:
    """Create tables (and the readings TTL) when missing. For tests and DynamoDB Local; AWS uses OpenTofu."""
    client = client or boto3.client(
        "dynamodb", region_name=s.aws_region, endpoint_url=s.ddb_endpoint_url or None
    )
    for spec in table_specs(s):
        try:
            client.create_table(**spec)
        except ClientError as e:
            if e.response["Error"]["Code"] != "ResourceInUseException":
                raise
        client.get_waiter("table_exists").wait(TableName=spec["TableName"])
    client.update_time_to_live(
        TableName=s.ddb_table_readings,
        TimeToLiveSpecification={"Enabled": True, "AttributeName": "expires_at"},
    )


if __name__ == "__main__":  # python -m app.cloud.repositories.tables
    from ..settings import get_settings

    ensure_tables(get_settings())
    print("tables ready")
