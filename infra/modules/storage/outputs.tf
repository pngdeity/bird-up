output "bucket_name" {
  description = "S3 pipeline bucket name"
  value       = aws_s3_bucket.pipeline.id
}

output "bucket_arn" {
  description = "S3 pipeline bucket ARN"
  value       = aws_s3_bucket.pipeline.arn
}

output "bucket_regional_domain_name" {
  description = "S3 bucket regional domain name"
  value       = aws_s3_bucket.pipeline.bucket_regional_domain_name
}
