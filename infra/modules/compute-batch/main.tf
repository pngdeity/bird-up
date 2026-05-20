# ═══════════════════════════════════════════════════════════════════════
# LAUNCH TEMPLATE (EBS volume for instances that download 300GB input)
# ═══════════════════════════════════════════════════════════════════════

resource "aws_launch_template" "main" {
  name = "${var.environment}-${var.project_name}-batch-lt"

  block_device_mappings {
    device_name = "/dev/xvda"
    ebs {
      volume_size           = var.ebs_volume_size_gb
      volume_type           = "gp3"
      delete_on_termination = true
      encrypted             = true
    }
  }

  tag_specifications {
    resource_type = "instance"
    tags = merge(var.tags, {
      Name = "${var.environment}-${var.project_name}-batch-instance"
    })
  }
}

# ═══════════════════════════════════════════════════════════════════════
# IAM — BATCH SERVICE + ECS INSTANCE
# ═══════════════════════════════════════════════════════════════════════

resource "aws_iam_role" "batch_service" {
  name = "${var.environment}-${var.project_name}-batch-svc-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "batch.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
  tags = var.tags
}

resource "aws_iam_role_policy_attachment" "batch_service" {
  role       = aws_iam_role.batch_service.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSBatchServiceRole"
}

resource "aws_iam_role" "ecs_instance" {
  name = "${var.environment}-${var.project_name}-ecs-instance-role"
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

resource "aws_iam_role_policy_attachment" "ecs_instance" {
  role       = aws_iam_role.ecs_instance.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonEC2ContainerServiceforEC2Role"
}

resource "aws_iam_instance_profile" "ecs_instance" {
  name = "${var.environment}-${var.project_name}-ecs-instance-profile"
  role = aws_iam_role.ecs_instance.name
}

# ═══════════════════════════════════════════════════════════════════════
# IAM — JOB ROLES (SURVEY, WORKER, MERGE)
# ═══════════════════════════════════════════════════════════════════════

resource "aws_iam_role" "survey_job" {
  name = "${var.environment}-${var.project_name}-survey-job-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
  tags = var.tags
}

resource "aws_iam_role_policy" "survey_job" {
  name = "${var.environment}-${var.project_name}-survey-job-policy"
  role = aws_iam_role.survey_job.name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject", "s3:ListBucket", "s3:DeleteObject"]
        Resource = [var.pipeline_bucket_arn, "${var.pipeline_bucket_arn}/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["states:SendTaskSuccess", "states:SendTaskFailure", "states:SendTaskHeartbeat"]
        Resource = aws_sfn_state_machine.pipeline.arn
      }
    ]
  })
}

resource "aws_iam_role" "worker_job" {
  name = "${var.environment}-${var.project_name}-worker-job-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
  tags = var.tags
}

resource "aws_iam_role_policy" "worker_job" {
  name = "${var.environment}-${var.project_name}-worker-job-policy"
  role = aws_iam_role.worker_job.name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["s3:GetObject", "s3:PutObject", "s3:ListBucket"]
      Resource = [var.pipeline_bucket_arn, "${var.pipeline_bucket_arn}/*"]
    }]
  })
}

resource "aws_iam_role" "merge_job" {
  name = "${var.environment}-${var.project_name}-merge-job-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
  tags = var.tags
}

resource "aws_iam_role_policy" "merge_job" {
  name = "${var.environment}-${var.project_name}-merge-job-policy"
  role = aws_iam_role.merge_job.name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject", "s3:PutObject", "s3:ListBucket", "s3:DeleteObject"]
        Resource = [var.pipeline_bucket_arn, "${var.pipeline_bucket_arn}/*"]
      },
      {
        Effect   = "Allow"
        Action   = ["states:SendTaskSuccess", "states:SendTaskFailure", "states:SendTaskHeartbeat"]
        Resource = aws_sfn_state_machine.pipeline.arn
      }
    ]
  })
}

# ═══════════════════════════════════════════════════════════════════════
# IAM — STEP FUNCTIONS EXECUTION ROLE
# ═══════════════════════════════════════════════════════════════════════

resource "aws_iam_role" "step_functions" {
  name = "${var.environment}-${var.project_name}-sfn-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "states.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
  tags = var.tags
}

resource "aws_iam_role_policy" "step_functions" {
  name = "${var.environment}-${var.project_name}-sfn-policy"
  role = aws_iam_role.step_functions.name
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["batch:SubmitJob", "batch:DescribeJobs", "batch:TerminateJob"]
        Resource = "*"
      },
      {
        Effect   = "Allow"
        Action   = ["events:PutTargets", "events:PutRule", "events:DescribeRule"]
        Resource = ["arn:aws:events:*:*:rule/StepFunctionsGetEventsForBatchJobsRule"]
      },
      {
        Effect   = "Allow"
        Action   = "iam:PassRole"
        Resource = [
          aws_iam_role.survey_job.arn,
          aws_iam_role.worker_job.arn,
          aws_iam_role.merge_job.arn
        ]
      }
    ]
  })
}

# ═══════════════════════════════════════════════════════════════════════
# COMPUTE ENVIRONMENT + JOB QUEUE
# ═══════════════════════════════════════════════════════════════════════

resource "aws_batch_compute_environment" "main" {
  compute_environment_name = "${var.environment}-${var.project_name}-ce"
  type                     = "MANAGED"
  state                    = "ENABLED"
  service_role             = aws_iam_role.batch_service.arn

  compute_resources {
    type                = "SPOT"
    allocation_strategy = "SPOT_CAPACITY_OPTIMIZED"
    bid_percentage      = 100
    spot_iam_fleet_role = aws_iam_role.batch_service.arn

    min_vcpus     = 0
    desired_vcpus = 0
    max_vcpus     = var.max_vcpus

    instance_type = var.instance_types

    subnets            = var.subnet_ids
    security_group_ids = [var.security_group_id]
    instance_role      = aws_iam_instance_profile.ecs_instance.arn

    launch_template {
      launch_template_id = aws_launch_template.main.id
    }

    tags = var.tags
  }
}

resource "aws_batch_job_queue" "main" {
  name                = "${var.environment}-${var.project_name}-queue"
  state               = "ENABLED"
  priority            = 1
  compute_environments = [aws_batch_compute_environment.main.arn]
  tags                = var.tags
}

# ═══════════════════════════════════════════════════════════════════════
# JOB DEFINITIONS
# ═══════════════════════════════════════════════════════════════════════

resource "aws_batch_job_definition" "survey" {
  name = "${var.environment}-${var.project_name}-survey-job"
  type = "container"

  parameters = {
    task_token    = ""
    s3_input_path = ""
  }

  container_properties = jsonencode({
    command     = ["/app/BirdUp", "survey", "--task-token", "Ref::task_token", "--s3-input", "Ref::s3_input_path"]
    image       = "${aws_ecr_repository.main.repository_url}:${var.worker_image_tag}"
    jobRoleArn  = aws_iam_role.survey_job.arn
    vcpus       = 4
    memory      = 16384
    environment = [{ name = "PIPELINE_BUCKET", value = var.pipeline_bucket_name }]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.batch.name
        "awslogs-region"        = data.aws_region.current.name
        "awslogs-stream-prefix" = "survey"
      }
    }
  })

  platform_capabilities = ["EC2"]
  timeout { attempt_duration_seconds = 3600 }
  tags = var.tags
}

resource "aws_batch_job_definition" "worker" {
  name = "${var.environment}-${var.project_name}-worker-job"
  type = "container"

  parameters = {
    chunk_path = ""
    chunk_id   = ""
  }

  container_properties = jsonencode({
    command     = ["/app/BirdUp", "extract", "Ref::chunk_path", "Ref::chunk_id"]
    image       = "${aws_ecr_repository.main.repository_url}:${var.worker_image_tag}"
    jobRoleArn  = aws_iam_role.worker_job.arn
    vcpus       = 4
    memory      = 8192
    environment = [{ name = "PIPELINE_BUCKET", value = var.pipeline_bucket_name }]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.batch.name
        "awslogs-region"        = data.aws_region.current.name
        "awslogs-stream-prefix" = "worker"
      }
    }
  })

  platform_capabilities = ["EC2"]
  timeout { attempt_duration_seconds = 1800 }
  tags = var.tags
}

resource "aws_batch_job_definition" "merge" {
  name = "${var.environment}-${var.project_name}-merge-job"
  type = "container"

  parameters = {
    task_token = ""
  }

  container_properties = jsonencode({
    command     = ["/app/BirdUp", "merge", "--task-token", "Ref::task_token"]
    image       = "${aws_ecr_repository.main.repository_url}:${var.worker_image_tag}"
    jobRoleArn  = aws_iam_role.merge_job.arn
    vcpus       = 4
    memory      = 32768
    environment = [{ name = "PIPELINE_BUCKET", value = var.pipeline_bucket_name }]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.batch.name
        "awslogs-region"        = data.aws_region.current.name
        "awslogs-stream-prefix" = "merge"
      }
    }
  })

  platform_capabilities = ["EC2"]
  timeout { attempt_duration_seconds = 3600 }
  tags = var.tags
}

# ═══════════════════════════════════════════════════════════════════════
# STEP FUNCTIONS STATE MACHINE (was missing from original — referenced by IAM)
# ═══════════════════════════════════════════════════════════════════════

resource "aws_sfn_state_machine" "pipeline" {
  name     = "${var.environment}-${var.project_name}-sfn"
  role_arn = aws_iam_role.step_functions.arn

  definition = jsonencode({
    Comment = "PDF Extraction Pipeline"
    StartAt = "Survey"
    States = {
      Survey = {
        Type     = "Task"
        Resource = "arn:aws:states:::batch:submitJob.sync"
        Parameters = {
          JobName       = "${var.environment}-${var.project_name}-survey"
          JobDefinition = aws_batch_job_definition.survey.arn
          JobQueue      = aws_batch_job_queue.main.arn
          Parameters    = { "task_token.$" = "$$.Task.Token", "s3_input_path.$" = "$.input_path" }
        }
        Next = "FanOut"
      }
      FanOut = {
        Type               = "Map"
        ItemsPath          = "$.chunks"
        MaxConcurrency     = 50
        ItemProcessor = {
          StartAt = "ExtractChunk"
          States = {
            ExtractChunk = {
              Type     = "Task"
              Resource = "arn:aws:states:::batch:submitJob.sync"
              Parameters = {
                JobName       = "States.Format('{}-worker-{}', $$.StateMachine.Name, $$.Map.Item.Value.chunk_id)"
                JobDefinition = aws_batch_job_definition.worker.arn
                JobQueue      = aws_batch_job_queue.main.arn
                Parameters    = { "chunk_path.$" = "$$.Map.Item.Value.chunk_path", "chunk_id.$" = "$$.Map.Item.Value.chunk_id" }
              }
              End = true
            }
          }
        }
        Next = "Merge"
      }
      Merge = {
        Type     = "Task"
        Resource = "arn:aws:states:::batch:submitJob.sync"
        Parameters = {
          JobName       = "${var.environment}-${var.project_name}-merge"
          JobDefinition = aws_batch_job_definition.merge.arn
          JobQueue      = aws_batch_job_queue.main.arn
          Parameters    = { "task_token.$" = "$$.Task.Token" }
        }
        End = true
      }
    }
  })

  tags = var.tags
}

# ═══════════════════════════════════════════════════════════════════════
# ECR
# ═══════════════════════════════════════════════════════════════════════

resource "aws_ecr_repository" "main" {
  name = "${var.environment}-${var.project_name}-worker"
  image_scanning_configuration { scan_on_push = true }
  image_tag_mutability = "MUTABLE"
  tags                 = var.tags
}

resource "aws_ecr_lifecycle_policy" "main" {
  repository = aws_ecr_repository.main.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep last 10 images"
      selection    = { tagStatus = "any", countType = "imageCountMoreThan", countNumber = 10 }
      action       = { type = "expire" }
    }]
  })
}

# ═══════════════════════════════════════════════════════════════════════
# CLOUDWATCH
# ═══════════════════════════════════════════════════════════════════════

resource "aws_cloudwatch_log_group" "batch" {
  name              = "/aws/batch/${var.environment}-${var.project_name}"
  retention_in_days = 30
  tags              = var.tags
}

data "aws_region" "current" {}
