output "vpc_id" {
  description = "VPC ID"
  value       = aws_vpc.main.id
}

output "subnet_ids" {
  description = "Public subnet IDs"
  value       = [for s in aws_subnet.public : s.id]
}

output "route_table_ids" {
  description = "Public route table IDs (for S3 VPC endpoint)"
  value       = [aws_route_table.public.id]
}

output "security_group_id" {
  description = "Default security group ID"
  value       = aws_security_group.main.id
}
