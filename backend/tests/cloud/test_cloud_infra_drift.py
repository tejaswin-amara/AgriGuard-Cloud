"""infra/tofu/data.tf must describe the same tables as the code that reads and writes them."""

from pathlib import Path

from app.cloud.repositories.tables import table_specs
from cloud_helpers import make_settings

TF = (Path(__file__).resolve().parents[3] / "infra" / "tofu" / "data.tf").read_text()


def test_tables_indexes_and_ttl_match_terraform():
    specs = table_specs(make_settings())
    assert len(specs) == TF.count('resource "aws_dynamodb_table"')
    for spec in specs:
        assert f'name                        = "{spec["TableName"]}"' in TF
        for gsi in spec.get("GlobalSecondaryIndexes", []):
            assert f'name            = "{gsi["IndexName"]}"' in TF
            keys = {k["KeyType"]: k["AttributeName"] for k in gsi["KeySchema"]}
            assert (
                f'hash_key        = "{keys["HASH"]}"' in TF
                and f'range_key       = "{keys["RANGE"]}"' in TF
            )
        for a in spec["AttributeDefinitions"]:
            assert f'name = "{a["AttributeName"]}"' in TF
    assert 'attribute_name = "expires_at"' in TF
