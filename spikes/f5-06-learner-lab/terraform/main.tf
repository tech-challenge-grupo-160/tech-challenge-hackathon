# Testa as duas formas de criar o bucket por Terraform no Learner Lab.
#
# `direto` usa aws_s3_bucket. Os scripts da Fase 4 registram que a politica do
# lab nega s3:GetBucketObjectLockConfiguration, que o provider sempre le, e que
# por isso o recurso falha. O teste confirma se ainda e assim.
#
# `cfn` cria o mesmo bucket com CloudFormation, chamado pelo Terraform: o
# provider so le a stack, nunca o bucket.
#
# State local e descartavel: `spike.sh limpar` remove tudo pela API.

terraform {
  required_version = ">= 1.9.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

variable "prefixo" { type = string }

variable "local" {
  type        = bool
  default     = false
  description = "true quando o alvo e o LocalStack"
}

provider "aws" {
  region            = "us-east-1"
  s3_use_path_style = var.local
}

# Sem log de acesso de proposito: o bucket e vazio, dura minutos e o log exigiria
# um segundo bucket. Nos buckets definitivos isso se decide na F5-10.
resource "aws_s3_bucket" "direto" { # NOSONAR
  bucket        = "${var.prefixo}-tf"
  force_destroy = true
}

resource "aws_s3_bucket_policy" "direto" {
  bucket = aws_s3_bucket.direto.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "SomenteHttps"
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource  = [aws_s3_bucket.direto.arn, "${aws_s3_bucket.direto.arn}/*"]
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
    }]
  })
}

resource "aws_cloudformation_stack" "cfn" {
  name = "${var.prefixo}-cfn"

  template_body = jsonencode({
    Resources = {
      Videos = {
        Type = "AWS::S3::Bucket"
        Properties = {
          BucketName = "${var.prefixo}-cfn"
          PublicAccessBlockConfiguration = {
            BlockPublicAcls       = true
            BlockPublicPolicy     = true
            IgnorePublicAcls      = true
            RestrictPublicBuckets = true
          }
          LifecycleConfiguration = {
            Rules = [{ Id = "expira", Status = "Enabled", ExpirationInDays = 7 }]
          }
          CorsConfiguration = {
            CorsRules = [{ AllowedMethods = ["PUT", "GET"], AllowedOrigins = ["*"], AllowedHeaders = ["*"] }]
          }
        }
      }
    }
  })
}
