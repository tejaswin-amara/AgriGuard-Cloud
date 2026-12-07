resource "aws_cloudwatch_log_group" "app" {
  for_each          = toset(["/agri/backend", "/agri/nginx"])
  name              = each.key
  retention_in_days = var.log_retention_days
}

resource "aws_sns_topic" "page" {
  name         = "${local.p}-alerts-page"
  display_name = "[PAGE] ${local.p}"
}

resource "aws_sns_topic" "ticket" {
  name         = "${local.p}-alerts-ticket"
  display_name = "[TICKET] ${local.p}"
}

resource "aws_sns_topic_subscription" "page_email" {
  topic_arn = aws_sns_topic.page.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

resource "aws_sns_topic_subscription" "ticket_email" {
  topic_arn = aws_sns_topic.ticket.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

locals {
  lb_dim = { LoadBalancer = aws_lb.main.arn_suffix }
  tg_dim = { LoadBalancer = aws_lb.main.arn_suffix, TargetGroup = aws_lb_target_group.app.arn_suffix }
  page   = [aws_sns_topic.page.arn]
  ticket = [aws_sns_topic.ticket.arn]
  rb     = "Runbook: docs/runbooks/"
}

# ---- Application health and processing (SLO signals)
resource "aws_cloudwatch_metric_alarm" "alb_5xx" {
  alarm_name          = "${local.p}-alb-5xx-high"
  alarm_description   = "Target 5xx above 5 in 5 min. ${local.rb}incident-response.md"
  namespace           = "AWS/ApplicationELB"
  metric_name         = "HTTPCode_Target_5XX_Count"
  dimensions          = local.lb_dim
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 5
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = local.page
}

resource "aws_cloudwatch_metric_alarm" "unhealthy_hosts" {
  alarm_name          = "${local.p}-alb-unhealthy-hosts"
  alarm_description   = "At least one target failing health checks for 3 min. ${local.rb}rollback.md"
  namespace           = "AWS/ApplicationELB"
  metric_name         = "UnHealthyHostCount"
  dimensions          = local.tg_dim
  statistic           = "Maximum"
  period              = 60
  evaluation_periods  = 3
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = local.page
}

resource "aws_cloudwatch_metric_alarm" "latency_p95" {
  alarm_name          = "${local.p}-alb-latency-p95"
  alarm_description   = "p95 target response time above 1 s for 5 min. ${local.rb}incident-response.md"
  namespace           = "AWS/ApplicationELB"
  metric_name         = "TargetResponseTime"
  dimensions          = local.lb_dim
  extended_statistic  = "p95"
  period              = 60
  evaluation_periods  = 5
  threshold           = 1
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = local.ticket
}

resource "aws_cloudwatch_metric_alarm" "ingest_errors" {
  alarm_name          = "${local.p}-ingest-errors"
  alarm_description   = "ProcessingErrors above 10 in 5 min. ${local.rb}dependency-outage.md"
  namespace           = "AgriMonitor/Ingest"
  metric_name         = "ProcessingErrors"
  dimensions          = { Service = "backend" }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 10
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = local.page
}

resource "aws_cloudwatch_metric_alarm" "ingest_silent" {
  alarm_name          = "${local.p}-ingest-silent"
  alarm_description   = "No readings ingested for 10 min (simulator or pipeline stopped). ${local.rb}incident-response.md"
  namespace           = "AgriMonitor/Ingest"
  metric_name         = "ReadingsIngested"
  dimensions          = { Service = "backend" }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 2
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  treat_missing_data  = "breaching"
  alarm_actions       = local.ticket
}

# ---- Infrastructure utilization
resource "aws_cloudwatch_metric_alarm" "cpu_high" {
  alarm_name          = "${local.p}-cpu-high"
  alarm_description   = "ASG average CPU above 70% for 10 min: scaling is not keeping up."
  namespace           = "AWS/EC2"
  metric_name         = "CPUUtilization"
  dimensions          = { AutoScalingGroupName = aws_autoscaling_group.app.name }
  statistic           = "Average"
  period              = 300
  evaluation_periods  = 2
  threshold           = 70
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = local.ticket
}

resource "aws_cloudwatch_metric_alarm" "ddb_write_throttles" {
  alarm_name          = "${local.p}-ddb-write-throttles"
  alarm_description   = "DynamoDB write throttling on readings. ${local.rb}dependency-outage.md"
  namespace           = "AWS/DynamoDB"
  metric_name         = "WriteThrottleEvents"
  dimensions          = { TableName = aws_dynamodb_table.readings.name }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"
  alarm_actions       = local.page
}

resource "aws_cloudwatch_composite_alarm" "platform_degraded" {
  alarm_name        = "${local.p}-platform-degraded"
  alarm_description = "Unhealthy hosts and 5xx together: one signal instead of two. ${local.rb}incident-response.md"
  alarm_rule        = "ALARM(\"${aws_cloudwatch_metric_alarm.unhealthy_hosts.alarm_name}\") AND ALARM(\"${aws_cloudwatch_metric_alarm.alb_5xx.alarm_name}\")"
  alarm_actions     = local.page
}

# ---- Availability SLO 99.5% (docs/architecture/slo.md): multi-window burn rate on the 5xx ratio.
locals {
  slo_rows = {
    page-14x = { period_long = 3600, period_short = 300, threshold = 0.072, topic = local.page, sev = "page" }
    page-6x  = { period_long = 21600, period_short = 1800, threshold = 0.03, topic = local.page, sev = "page" }
    tick-3x  = { period_long = 86400, period_short = 7200, threshold = 0.015, topic = local.ticket, sev = "ticket" }
  }
  windows = merge(
    { for k, v in local.slo_rows : "${k}-long" => { period = v.period_long, threshold = v.threshold } },
    { for k, v in local.slo_rows : "${k}-short" => { period = v.period_short, threshold = v.threshold } },
  )
}

resource "aws_cloudwatch_metric_alarm" "slo_burn" {
  for_each            = local.windows
  alarm_name          = "${local.p}-slo-avail-${each.key}"
  alarm_description   = "5xx ratio above ${each.value.threshold} over ${each.value.period}s (burn-rate window). ${local.rb}incident-response.md"
  comparison_operator = "GreaterThanThreshold"
  threshold           = each.value.threshold
  evaluation_periods  = 1
  treat_missing_data  = "notBreaching"

  metric_query {
    id          = "ratio"
    expression  = "IF(req > 0, errs / req, 0)"
    label       = "5xx ratio"
    return_data = true
  }
  metric_query {
    id = "errs"
    metric {
      namespace   = "AWS/ApplicationELB"
      metric_name = "HTTPCode_Target_5XX_Count"
      dimensions  = local.lb_dim
      period      = each.value.period
      stat        = "Sum"
    }
  }
  metric_query {
    id = "req"
    metric {
      namespace   = "AWS/ApplicationELB"
      metric_name = "RequestCount"
      dimensions  = local.lb_dim
      period      = each.value.period
      stat        = "Sum"
    }
  }
}

resource "aws_cloudwatch_composite_alarm" "slo_burn" {
  for_each          = local.slo_rows
  alarm_name        = "${local.p}-slo-avail-${each.key}"
  alarm_description = "Availability error budget burning fast (${each.key}). Fires only when the long and short windows both breach. ${local.rb}incident-response.md"
  alarm_rule        = "ALARM(\"${aws_cloudwatch_metric_alarm.slo_burn["${each.key}-long"].alarm_name}\") AND ALARM(\"${aws_cloudwatch_metric_alarm.slo_burn["${each.key}-short"].alarm_name}\")"
  alarm_actions     = each.value.topic
}

# ---- Budget
resource "aws_budgets_budget" "monthly" {
  name         = "${local.p}-monthly"
  budget_type  = "COST"
  limit_amount = tostring(var.monthly_budget_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.alert_email]
  }
  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = [var.alert_email]
  }
}

# ---- Dashboard
resource "aws_cloudwatch_dashboard" "overview" {
  dashboard_name = "agri-monitor-overview"
  dashboard_body = jsonencode({
    widgets = [
      {
        type = "metric", x = 0, y = 0, width = 8, height = 6
        properties = {
          title = "App health: hosts", region = var.region, view = "timeSeries", stat = "Maximum", period = 60
          metrics = [
            ["AWS/ApplicationELB", "HealthyHostCount", "LoadBalancer", aws_lb.main.arn_suffix, "TargetGroup", aws_lb_target_group.app.arn_suffix],
            [".", "UnHealthyHostCount", ".", ".", ".", "."]
          ]
        }
      },
      {
        type = "metric", x = 8, y = 0, width = 8, height = 6
        properties = {
          title = "App health: 5xx and requests", region = var.region, view = "timeSeries", stat = "Sum", period = 60
          metrics = [
            ["AWS/ApplicationELB", "HTTPCode_Target_5XX_Count", "LoadBalancer", aws_lb.main.arn_suffix],
            [".", "RequestCount", ".", "."]
          ]
        }
      },
      {
        type = "metric", x = 16, y = 0, width = 8, height = 6
        properties = {
          title   = "p95 response time (s)", region = var.region, view = "timeSeries", period = 60
          metrics = [["AWS/ApplicationELB", "TargetResponseTime", "LoadBalancer", aws_lb.main.arn_suffix, { stat = "p95" }]]
        }
      },
      {
        type = "metric", x = 0, y = 6, width = 12, height = 6
        properties = {
          title = "Processing: ingested vs errors", region = var.region, view = "timeSeries", stat = "Sum", period = 60
          metrics = [
            ["AgriMonitor/Ingest", "ReadingsIngested", "Service", "backend"],
            [".", "ProcessingErrors", ".", "."],
            [".", "ValidationRejects", ".", "."]
          ]
        }
      },
      {
        type = "metric", x = 12, y = 6, width = 12, height = 6
        properties = {
          title = "Ingest latency (ms)", region = var.region, view = "timeSeries", period = 60
          metrics = [
            ["AgriMonitor/Ingest", "IngestLatencyMs", "Service", "backend", { stat = "Average" }],
            ["...", { stat = "p95" }]
          ]
        }
      },
      {
        type = "metric", x = 0, y = 12, width = 8, height = 6
        properties = {
          title = "Infrastructure: CPU and memory", region = var.region, view = "timeSeries", stat = "Average", period = 60
          metrics = [
            ["AWS/EC2", "CPUUtilization", "AutoScalingGroupName", aws_autoscaling_group.app.name],
            ["CWAgent", "mem_used_percent", "AutoScalingGroupName", aws_autoscaling_group.app.name]
          ]
        }
      },
      {
        type = "metric", x = 8, y = 12, width = 8, height = 6
        properties = {
          title = "Scaling: instances in service", region = var.region, view = "timeSeries", stat = "Average", period = 60
          metrics = [
            ["AWS/AutoScaling", "GroupInServiceInstances", "AutoScalingGroupName", aws_autoscaling_group.app.name],
            [".", "GroupDesiredCapacity", ".", "."]
          ]
        }
      },
      {
        type = "metric", x = 16, y = 12, width = 8, height = 6
        properties = {
          title = "DynamoDB: capacity and throttles", region = var.region, view = "timeSeries", stat = "Sum", period = 60
          metrics = [
            ["AWS/DynamoDB", "ConsumedWriteCapacityUnits", "TableName", aws_dynamodb_table.readings.name],
            [".", "ConsumedReadCapacityUnits", ".", "."],
            [".", "WriteThrottleEvents", ".", "."]
          ]
        }
      },
      {
        type = "log", x = 0, y = 18, width = 24, height = 6
        properties = {
          title = "Last 20 errors", region = var.region, view = "table"
          query = "SOURCE '/agri/backend' | fields @timestamp, level, error_code, device_id, msg | filter level = 'ERROR' | sort @timestamp desc | limit 20"
        }
      }
    ]
  })
}
