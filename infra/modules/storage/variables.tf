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

variable "bucket_name" {
  description = "S3 bucket name (leave empty to auto-generate)"
  type        = string
  default     = ""
}

variable "vpc_id" {
  description = "VPC ID for S3 gateway endpoint"
  type        = string
}

variable "route_table_ids" {
  description = "Route table IDs to associate with the S3 gateway endpoint"
  type        = list(string)
}

variable "tags" {
  description = "Additional resource tags"
  type        = map(string)
  default     = {}
}
