output "alb_dns_name" {
  value = aws_lb.main.dns_name
}

output "public_url" {
  value = var.enable_cloudfront ? "https://${aws_cloudfront_distribution.main[0].domain_name}" : (var.acm_certificate_arn == "" ? "http://${aws_lb.main.dns_name}" : "https://${aws_lb.main.dns_name}")
}

output "ecr_repositories" {
  value = { for k, r in aws_ecr_repository.app : k => r.repository_url }
}

output "asg_name" {
  value = aws_autoscaling_group.app.name
}

output "dashboard_url" {
  value = "https://${var.region}.console.aws.amazon.com/cloudwatch/home?region=${var.region}#dashboards:name=${aws_cloudwatch_dashboard.overview.dashboard_name}"
}

output "alarm_topics" {
  value = { page = aws_sns_topic.page.arn, ticket = aws_sns_topic.ticket.arn }
}

output "vpc_id" {
  value = aws_vpc.main.id
}
