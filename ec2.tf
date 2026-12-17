data "aws_ec2_instance_type" "selected" {
  instance_type = var.instance_type
}

locals {
  instance_arch = data.aws_ec2_instance_type.selected.supported_architectures[0]
}

data "aws_ami" "al2023" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["al2023-ami-2023.*-${local.instance_arch}"]
  }

  filter {
    name   = "architecture"
    values = [local.instance_arch]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

resource "aws_instance" "ts6" {
  ami                                  = data.aws_ami.al2023.id
  instance_type                        = var.instance_type
  subnet_id                            = aws_subnet.public.id
  vpc_security_group_ids               = [aws_security_group.ts6.id]
  iam_instance_profile                 = aws_iam_instance_profile.ec2_ssm.name
  associate_public_ip_address          = true
  instance_initiated_shutdown_behavior = "stop"
  user_data_replace_on_change          = false

  # Aplica credit_specification apenas caso instance_type seja alterado para família burstable (t4g.*)
  dynamic "credit_specification" {
    for_each = startswith(var.instance_type, "t") ? [1] : []
    content {
      cpu_credits = "standard"
    }
  }

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  root_block_device {
    volume_type           = "gp3"
    volume_size           = var.ebs_volume_size_gb
    iops                  = 3000
    throughput            = 125
    encrypted             = true
    delete_on_termination = true
  }

  user_data = templatefile("${path.module}/templates/user_data.sh.tftpl", {
    project_name                 = var.project_name
    aws_region                   = var.aws_region
    idle_minutes_before_shutdown = var.idle_minutes_before_shutdown
    boot_grace_minutes           = var.boot_grace_minutes
    duckdns_subdomain            = local.duckdns_subdomain
    duckdns_token                = var.duckdns_token
  })

  tags = {
    Name = "${var.project_name}-server"
  }

  lifecycle {
    # Evita recriar o servidor (e perder dados do disco EBS) quando a AWS lançar novas AMIs semanais
    ignore_changes = [ami, user_data]
  }
}
