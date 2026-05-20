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
}

variable "vpc_id" {
  description = "VPC ID (unused locally but accepted for interface consistency)"
  type        = string
}

variable "subnet_ids" {
  description = "Subnet IDs for the Batch compute environment"
  type        = list(string)
}

variable "security_group_id" {
  description = "Security group ID"
  type        = string
}

variable "pipeline_bucket_arn" {
  description = "S3 pipeline bucket ARN"
  type        = string
}

variable "pipeline_bucket_name" {
  description = "S3 pipeline bucket name"
  type        = string
}

variable "max_vcpus" {
  description = "Maximum vCPUs for the Batch compute environment"
  type        = number
  default     = 256
}

variable "instance_types" {
  description = "EC2 instance types for Batch"
  type        = list(string)
  default     = ["c6i.xlarge", "c6a.xlarge", "c5.xlarge"]
}

variable "ebs_volume_size_gb" {
  description = "EBS volume size in GB for Batch instance root volumes"
  type        = number
  default     = 500
}

variable "worker_image_tag" {
  description = "Docker image tag for worker container"
  type        = string
  default     = "latest"
}

variable "tags" {
  description = "Additional resource tags"
  type        = map(string)
  default     = {}
}
