
terraform {
  required_version = ">= 1.17.0"

  cloud {
    organization = "cc-recomendador"

    workspaces {
      name = "cc-hito3-aws"
    }
  }

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "CC-Hito3"
      Environment = "lab"
      ManagedBy   = "Terraform"
    }
  }
}

