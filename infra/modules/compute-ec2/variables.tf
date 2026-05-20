variable "environment" {
  description = "Deployment environment"
  type        = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be: dev, stagin, prod"
  }
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
}

variable "vpc_id" {
  description = "VPC ID (unused locally but accepted for module interface consistency)"
  type        = string
}

variable "subnet_id" {
  description = "Subnet ID for the EC2 instance"
  type        = string
}

variable "security_group_id" {
  description = "Security group ID for the EC2 instance"
  type        = string
}

variable "pipeline_bucket_arn" {
  description = "S3 pipeline bucket ARN for IAM policy"
  type        = string
}

variable "pipeline_bucket_name" {
  description = "S3 pipeline bucket name for userdata"
  type        = string
}

variable "ebs_volume_size_gb" {
  description = "Size in GB for the EBS data volume (input 300GB + output ~300GB + overhead)"
  type        = number
  default     = 1200
}

variable "instance_type" {
  description = "EC2 instance type"
  type        = string
  default     = "m7i.4xlarge"
}

variable "pipeline_version" {
  description = "Version tag of the pipeline binary in S3 (release/ subpath)"
  type        = string
  default     = "latest"
}

variable "extraction_workers" {
  description = "Number of extraction worker processes (default: nproc)"
  type        = number
  default     = 0
}

variable "tags" {
  description = "Additional resource tags"
  type        = map(string)
  default     = {}
}
