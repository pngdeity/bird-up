data "aws_ami" "amazon_linux_2023" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["al2023-ami-2023*-x86_64"]
  }
}

resource "aws_iam_role" "instance" {
  name = "${var.environment}-${var.project_name}-instance-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
  tags = var.tags
}

resource "aws_iam_role_policy" "s3_access" {
  name = "${var.environment}-${var.project_name}-instance-s3-policy"
  role = aws_iam_role.instance.name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["s3:GetObject", "s3:PutObject", "s3:ListBucket"]
      Resource = [var.pipeline_bucket_arn, "${var.pipeline_bucket_arn}/*"]
    }]
  })
}

resource "aws_iam_instance_profile" "instance" {
  name = "${var.environment}-${var.project_name}-instance-profile"
  role = aws_iam_role.instance.name
}

resource "aws_ebs_volume" "data" {
  availability_zone = aws_instance.extraction.availability_zone
  size              = var.ebs_volume_size_gb
  type              = "gp3"
  encrypted         = true

  tags = merge(var.tags, {
    Name = "${var.environment}-${var.project_name}-data-volume"
  })
}

resource "aws_volume_attachment" "data" {
  device_name = "/dev/sdf"
  volume_id   = aws_ebs_volume.data.id
  instance_id = aws_instance.extraction.id
}

resource "aws_instance" "extraction" {
  ami                    = data.aws_ami.amazon_linux_2023.id
  instance_type          = var.instance_type
  subnet_id              = var.subnet_id
  vpc_security_group_ids = [var.security_group_id]
  iam_instance_profile   = aws_iam_instance_profile.instance.name

  root_block_device {
    volume_type = "gp3"
    volume_size = 30
    encrypted   = true
  }

  user_data = base64encode(templatefile("${path.module}/templates/userdata.sh.tftpl", {
    bucket_name      = var.pipeline_bucket_name
    pipeline_version = var.pipeline_version
    workers          = var.extraction_workers
    compute_mode     = var.environment
  }))

  metadata_options {
    http_endpoint = "enabled"
    http_tokens   = "required"
  }

  tags = merge(var.tags, {
    Name = "${var.environment}-${var.project_name}-extraction"
  })
}

resource "aws_cloudwatch_log_group" "instance" {
  name              = "/aws/ec2/${var.environment}-${var.project_name}"
  retention_in_days = 30
  tags              = var.tags
}
