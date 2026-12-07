# Mirrors backend/app/cloud/repositories/tables.py; backend/tests/cloud/test_cloud_infra_drift.py guards the names.

resource "aws_dynamodb_table" "farms" {
  name                        = "agri_farms"
  billing_mode                = "PAY_PER_REQUEST"
  hash_key                    = "pk"
  range_key                   = "sk"
  deletion_protection_enabled = var.deletion_protection

  attribute {
    name = "pk"
    type = "S"
  }
  attribute {
    name = "sk"
    type = "S"
  }
  attribute {
    name = "farm_id"
    type = "S"
  }

  global_secondary_index {
    name            = "gsi_farm"
    hash_key        = "farm_id"
    range_key       = "pk"
    projection_type = "ALL"
  }

  point_in_time_recovery {
    enabled = true
  }
  server_side_encryption {
    enabled = true
  }
}

resource "aws_dynamodb_table" "readings" {
  name                        = "agri_readings"
  billing_mode                = "PAY_PER_REQUEST"
  hash_key                    = "pk"
  range_key                   = "sk"
  deletion_protection_enabled = var.deletion_protection

  attribute {
    name = "pk"
    type = "S"
  }
  attribute {
    name = "sk"
    type = "S"
  }
  attribute {
    name = "farm_id"
    type = "S"
  }
  attribute {
    name = "ts"
    type = "S"
  }

  global_secondary_index {
    name            = "gsi_farm_ts"
    hash_key        = "farm_id"
    range_key       = "ts"
    projection_type = "ALL"
  }

  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }
  point_in_time_recovery {
    enabled = true
  }
  server_side_encryption {
    enabled = true
  }
}

resource "aws_dynamodb_table" "alerts" {
  name                        = "agri_alerts"
  billing_mode                = "PAY_PER_REQUEST"
  hash_key                    = "farm_id"
  range_key                   = "sk"
  deletion_protection_enabled = var.deletion_protection

  attribute {
    name = "farm_id"
    type = "S"
  }
  attribute {
    name = "sk"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }
  server_side_encryption {
    enabled = true
  }
}
