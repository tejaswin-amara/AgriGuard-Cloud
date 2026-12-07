locals {
  create_role           = var.existing_instance_profile_name == ""
  instance_profile_name = local.create_role ? aws_iam_instance_profile.app[0].name : var.existing_instance_profile_name
}

data "aws_caller_identity" "me" {}

data "aws_iam_policy_document" "ec2_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "app" {
  count              = local.create_role ? 1 : 0
  name               = "${local.p}-app-instance"
  assume_role_policy = data.aws_iam_policy_document.ec2_assume.json
}

# Session Manager access instead of SSH (no port 22, no key pairs).
resource "aws_iam_role_policy_attachment" "ssm_core" {
  count      = local.create_role ? 1 : 0
  role       = aws_iam_role.app[0].name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

data "aws_iam_policy_document" "app" {
  statement {
    sid       = "Tables"
    actions   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:Query", "dynamodb:Scan", "dynamodb:BatchGetItem", "dynamodb:BatchWriteItem", "dynamodb:DescribeTable"]
    resources = flatten([for t in [aws_dynamodb_table.farms, aws_dynamodb_table.readings, aws_dynamodb_table.alerts] : [t.arn, "${t.arn}/index/*"]])
  }

  statement {
    sid       = "EcrAuth"
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"]
  }

  statement {
    sid       = "EcrPull"
    actions   = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability"]
    resources = [for r in aws_ecr_repository.app : r.arn]
  }

  statement {
    sid       = "Logs"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogStreams"]
    resources = ["arn:aws:logs:${var.region}:${data.aws_caller_identity.me.account_id}:log-group:/agri/*:*"]
  }

  statement {
    sid       = "AgentMetrics"
    actions   = ["cloudwatch:PutMetricData"]
    resources = ["*"]
    condition {
      test     = "StringEquals"
      variable = "cloudwatch:namespace"
      values   = ["CWAgent"]
    }
  }

  statement {
    sid       = "AdminToken"
    actions   = ["ssm:GetParameter"]
    resources = ["arn:aws:ssm:${var.region}:${data.aws_caller_identity.me.account_id}:parameter${var.admin_token_ssm_parameter}"]
  }
}

resource "aws_iam_role_policy" "app" {
  count  = local.create_role ? 1 : 0
  name   = "agri-app"
  role   = aws_iam_role.app[0].id
  policy = data.aws_iam_policy_document.app.json
}

resource "aws_iam_instance_profile" "app" {
  count = local.create_role ? 1 : 0
  name  = "${local.p}-app-instance"
  role  = aws_iam_role.app[0].name
}
