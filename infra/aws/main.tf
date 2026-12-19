terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}
variable "enabled" {
  description = "Opt in only after cost and change approval"
  type        = bool
  default     = false
}
variable "region" {
  type    = string
  default = "us-east-1"
}
variable "owner" {
  type    = string
  default = "cloudpulse-demo"
}
provider "aws" {
  region = var.region
}
module "demo" {
  count  = var.enabled ? 1 : 0
  source = "../modules/aws"
  owner  = var.owner
}
output "bucket" {
  value = one(module.demo[*].bucket)
}
