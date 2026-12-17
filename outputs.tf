output "wake_panel_url" {
  description = "Link HTTPS do painel web para você e seus amigos ligarem o TeamSpeak 6 sob demanda"
  value       = aws_lambda_function_url.wake_panel.function_url
}

output "ts6_address" {
  description = "Endereço principal para conectar no cliente TeamSpeak 6"
  value       = local.duckdns_fqdn != "" ? local.duckdns_fqdn : aws_instance.ts6.public_ip
}

output "instance_id" {
  description = "ID da instância EC2 do servidor TeamSpeak 6"
  value       = aws_instance.ts6.id
}

output "instance_type" {
  description = "Tipo da instância EC2 provisionada"
  value       = aws_instance.ts6.instance_type
}

output "availability_zone" {
  description = "Zona de disponibilidade selecionada automaticamente em sa-east-1"
  value       = aws_instance.ts6.availability_zone
}

output "initial_public_ip" {
  description = "IPv4 público inicial (muda a cada ciclo stop/start; use o DuckDNS ou o painel web)"
  value       = aws_instance.ts6.public_ip
}

output "get_admin_key_command" {
  description = "Comando para ler o Server Admin Privilege Key capturado no 1º boot (aguarde ~60s após o apply)"
  value       = "aws ssm get-parameter --region ${var.aws_region} --name '/${var.project_name}/admin_privilege_key' --with-decryption --query 'Parameter.Value' --output text"
}

output "ssm_shell_command" {
  description = "Comando para abrir terminal seguro na EC2 via AWS SSM (sem porta SSH aberta)"
  value       = "aws ssm start-session --region ${var.aws_region} --target ${aws_instance.ts6.id}"
}
