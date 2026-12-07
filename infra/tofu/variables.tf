variable "region" {
  type        = string
  default     = "ap-south-1"
  description = "AWS region (Mumbai: lowest latency from Hyderabad)."
}

variable "name_prefix" {
  type    = string
  default = "agri"
}

variable "azs" {
  type    = list(string)
  default = ["ap-south-1a", "ap-south-1b"]
}

variable "vpc_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "public_subnet_cidrs" {
  type    = list(string)
  default = ["10.20.0.0/24", "10.20.1.0/24"]
}

variable "app_subnet_cidrs" {
  type    = list(string)
  default = ["10.20.10.0/24", "10.20.11.0/24"]
}

variable "data_subnet_cidrs" {
  type    = list(string)
  default = ["10.20.20.0/24", "10.20.21.0/24"]
}

variable "enable_nat_gateway" {
  type        = bool
  default     = true
  description = "ADR-0008. A NAT gateway bills per hour while it exists; destroy the stack after demos. Set false only if you add interface endpoints."
}

variable "instance_type" {
  type    = string
  default = "t3.small"
}

variable "cpu_credits" {
  type        = string
  default     = "standard"
  description = "T3 credit mode. 'standard' avoids surprise surplus-credit charges; CPU may throttle under sustained load."

  validation {
    condition     = contains(["standard", "unlimited"], var.cpu_credits)
    error_message = "cpu_credits must be standard or unlimited."
  }
}

variable "asg_min" {
  type    = number
  default = 2
}

variable "asg_desired" {
  type    = number
  default = 2
}

variable "asg_max" {
  type    = number
  default = 4
}

variable "scale_cpu_target" {
  type    = number
  default = 50
}

variable "scale_requests_per_target" {
  type        = number
  default     = 100
  description = "ALBRequestCountPerTarget target. Lower it (for example 20) for a visible scale-out demo, then restore."
}

variable "image_tag" {
  type        = string
  description = "Image tag pushed to both ECR repositories (the git SHA from deploy.yml)."
}

variable "ingest_rate_per_minute" {
  type    = number
  default = 120
}

variable "admin_token_ssm_parameter" {
  type        = string
  default     = "/agri/admin-token"
  description = "SecureString created once by hand (aws ssm put-parameter ...). Never stored in tofu state."
}

variable "alert_email" {
  type        = string
  description = "Email subscribed to the alarm topics. Confirm the subscription email."
}

variable "monthly_budget_usd" {
  type    = number
  default = 25
}

variable "acm_certificate_arn" {
  type        = string
  default     = ""
  description = "ADR-0009 option B/C: attach an ACM certificate to get an HTTPS listener on the ALB."
}

variable "enable_cloudfront" {
  type        = bool
  default     = false
  description = "ADR-0009 option A: CloudFront in front of the ALB for HTTPS without a domain. Restricts the ALB to CloudFront."
}

variable "existing_instance_profile_name" {
  type        = string
  default     = ""
  description = "Lab accounts that cannot create IAM roles: name of a pre-made instance profile. Empty creates one."
}

variable "log_retention_days" {
  type    = number
  default = 14
}

variable "enable_flow_logs" {
  type    = bool
  default = true
}

variable "deletion_protection" {
  type        = bool
  default     = false
  description = "Keep false for a course project so tofu destroy works."
}
