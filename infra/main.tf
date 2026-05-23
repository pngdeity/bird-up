terraform {
  required_version = ">= 1.6"

  backend "s3" {
    key          = "pdf-extraction/terraform.tfstate"
    use_lockfile = true
  }

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Environment = var.environment
      Project     = "pdf-extraction"
      ManagedBy   = "opentofu"
    }
  }
}

data "aws_caller_identity" "current" {}
data "aws_region" "current" {}
data "aws_availability_zones" "available" {
  state = "available"
}

locals {
  name_prefix          = "${var.environment}-${var.project_name}"
  pipeline_bucket_name = var.pipeline_bucket_name != "" ? var.pipeline_bucket_name : "${local.name_prefix}-${data.aws_caller_identity.current.account_id}"
}

# Core modules
module "network" {
  source             = "./modules/network"
  environment        = var.environment
  project_name       = var.project_name
  vpc_cidr           = var.vpc_cidr
  availability_zones = var.availability_zones
  tags               = var.tags
}

module "storage" {
  source          = "./modules/storage"
  environment     = var.environment
  project_name    = var.project_name
  bucket_name     = local.pipeline_bucket_name
  vpc_id          = module.network.vpc_id
  route_table_ids = module.network.route_table_ids
  tags            = var.tags
}

# Compute: variable-driven toggling between ADR-004 (ec2, primary) and future distributed (batch)
module "compute_ec2" {
  count                = var.compute_mode == "ec2" ? 1 : 0
  source               = "./modules/compute-ec2"
  environment          = var.environment
  project_name         = var.project_name
  vpc_id               = module.network.vpc_id
  subnet_id            = module.network.subnet_ids[0]
  security_group_id    = module.network.security_group_id
  pipeline_bucket_arn  = module.storage.bucket_arn
  pipeline_bucket_name = module.storage.bucket_name
  ebs_volume_size_gb   = var.ebs_volume_size_gb
  instance_type        = var.instance_type
  tags                 = var.tags
}

module "compute_batch" {
  count                = var.compute_mode == "batch" ? 1 : 0
  source               = "./modules/compute-batch"
  environment          = var.environment
  project_name         = var.project_name
  vpc_id               = module.network.vpc_id
  subnet_ids           = module.network.subnet_ids
  security_group_id    = module.network.security_group_id
  pipeline_bucket_arn  = module.storage.bucket_arn
  pipeline_bucket_name = module.storage.bucket_name
  max_vcpus            = var.batch_max_vcpus
  instance_types       = var.batch_instance_types
  ebs_volume_size_gb   = var.ebs_volume_size_gb
  worker_image_tag     = var.worker_image_tag
  tags                 = var.tags
}
