output "vpc_id" {
  description = "VPC ID"
  value       = module.network.vpc_id
}

output "subnet_ids" {
  description = "Public subnet IDs"
  value       = module.network.subnet_ids
}

output "pipeline_bucket_name" {
  description = "S3 pipeline bucket name"
  value       = module.storage.bucket_name
}

output "pipeline_bucket_arn" {
  description = "S3 pipeline bucket ARN"
  value       = module.storage.bucket_arn
}

output "ec2_instance_id" {
  description = "EC2 extraction instance ID (ec2 mode)"
  value       = var.compute_mode == "ec2" ? module.compute_ec2[0].instance_id : null
}

output "ec2_private_ip" {
  description = "EC2 extraction instance private IP (ec2 mode)"
  value       = var.compute_mode == "ec2" ? module.compute_ec2[0].private_ip : null
}

output "batch_job_queue_arn" {
  description = "AWS Batch job queue ARN (batch mode)"
  value       = var.compute_mode == "batch" ? module.compute_batch[0].job_queue_arn : null
}

output "ecr_repository_url" {
  description = "ECR repository URL (batch mode)"
  value       = var.compute_mode == "batch" ? module.compute_batch[0].ecr_repository_url : null
}
