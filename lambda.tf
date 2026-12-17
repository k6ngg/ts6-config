data "archive_file" "wake_panel" {
  type        = "zip"
  source_file = "${path.module}/lambda/wake_panel.py"
  output_path = "${path.module}/.build/wake_panel.zip"
}

resource "aws_cloudwatch_log_group" "wake_panel" {
  name              = "/aws/lambda/${var.project_name}-wake-panel"
  retention_in_days = 7
}

resource "aws_lambda_function" "wake_panel" {
  function_name    = "${var.project_name}-wake-panel"
  role             = aws_iam_role.lambda_wake.arn
  handler          = "wake_panel.handler"
  runtime          = "python3.12"
  architectures    = ["arm64"]
  memory_size      = 128
  timeout          = 15
  filename         = data.archive_file.wake_panel.output_path
  source_code_hash = data.archive_file.wake_panel.output_base64sha256

  environment {
    variables = {
      INSTANCE_ID   = aws_instance.ts6.id
      WAKE_PIN_HASH = sha256("${var.project_name}:${var.wake_pin}")
      DUCKDNS_FQDN  = local.duckdns_fqdn
      PROJECT_NAME  = var.project_name
    }
  }

  depends_on = [aws_cloudwatch_log_group.wake_panel]
}

resource "aws_lambda_function_url" "wake_panel" {
  function_name      = aws_lambda_function.wake_panel.function_name
  authorization_type = "NONE"
}

# Permissão adicional de InvokeFunction para garantir acesso público via Function URL
# (a permissão FunctionURLAllowPublicAccess já é criada automaticamente pelo aws_lambda_function_url)
resource "aws_lambda_permission" "public_invoke" {
  statement_id  = "AllowPublicInvokeViaFunctionUrl"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.wake_panel.function_name
  principal     = "*"
}
