output "instance_id" {
  description = "EC2 extraction instance ID"
  value       = aws_instance.extraction.id
}

output "private_ip" {
  description = "EC2 extraction instance private IP"
  value       = aws_instance.extraction.private_ip
}

output "instance_profile_arn" {
  description = "IAM instance profile ARN"
  value       = aws_iam_instance_profile.instance.arn
}

output "data_volume_id" {
  description = "Persistent EBS data volume ID"
  value       = aws_ebs_volume.data.id
}
