variable "environment" {
  description = "Deployment environment"
  type        = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be: dev, staging, prod"
  }
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
  default     = "pdf-extract"
}

variable "region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "compute_mode" {
  description = "Compute deployment mode: 'ec2' (single machine, ADR-004 primary) or 'batch' (distributed, future)"
  type        = string
  default     = "ec2"
  validation {
    condition     = contains(["ec2", "batch"], var.compute_mode)
    error_message = "compute_mode must be: ec2, batch"
  }
}

variable "vpc_cidr" {
  description = "CIDR block for the VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "availability_zones" {
  description = "Availability zones for subnets (>=2 required)"
  type        = list(string)
  default     = ["us-east-1a", "us-east-1b"]
  validation {
    condition     = length(var.availability_zones) >= 2
    error_message = "At least 2 availability zones required"
  }
}

variable "pipeline_bucket_name" {
  description = "S3 bucket name (auto-generated if empty)"
  type        = string
  default     = ""
}

variable "ebs_volume_size_gb" {
  description = "EBS volume size in GB for data (input 300GB + output ~300GB + overhead)"
  type        = number
  default     = 1200
}

variable "instance_type" {
  description = "EC2 instance type for extraction (ec2 mode)"
  type        = string
  default     = "m7i.4xlarge"
}

variable "batch_max_vcpus" {
  description = "Maximum vCPUs for Batch compute environment (batch mode)"
  type        = number
  default     = 256
}

variable "batch_instance_types" {
  description = "EC2 instance types for Batch compute (batch mode)"
  type        = list(string)
  default     = ["c6i.xlarge", "c6a.xlarge", "c5.xlarge"]
}

variable "worker_image_tag" {
  description = "Docker image tag for Batch container (batch mode)"
  type        = string
  default     = "latest"
}

variable "tags" {
  description = "Additional resource tags"
  type        = map(string)
  default     = {}
}
