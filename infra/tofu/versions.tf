terraform {
  required_version = ">= 1.8.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project   = "agri-monitor"
      Course    = "CDIS-25CS2206E"
      ManagedBy = "opentofu"
    }
  }
}
