terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.0"
    }
  }
}
variable "owner" {
  type = string
}
resource "aws_s3_bucket" "demo" {
  bucket_prefix = "cloudpulse-demo-"
  force_destroy = false
  tags          = { Environment = "demo", Owner = var.owner }
}
resource "aws_s3_bucket_public_access_block" "private" {
  bucket                  = aws_s3_bucket.demo.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
output "bucket" {
  value = aws_s3_bucket.demo.bucket
}
