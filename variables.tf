variable "aws_region" {
  description = "Região AWS onde o servidor será hospedado (sa-east-1 = São Paulo)"
  type        = string
  default     = "sa-east-1"
}

variable "project_name" {
  description = "Prefixo identificador dos recursos na AWS"
  type        = string
  default     = "ts6-ondemand"

  validation {
    condition     = can(regex("^[a-z0-9-]+$", var.project_name))
    error_message = "O project_name deve conter apenas letras minúsculas, números e hífens."
  }
}

variable "instance_type" {
  description = "Tipo da instância EC2 (c7i-flex.large = 2 vCPU Intel Xeon, 4 GiB RAM, elegível no AWS Free Plan)"
  type        = string
  default     = "c7i-flex.large"
}

variable "ebs_volume_size_gb" {
  description = "Tamanho do disco SSD EBS gp3 em GB (sistema + arquivos do TeamSpeak 6)"
  type        = number
  default     = 20

  validation {
    condition     = var.ebs_volume_size_gb >= 8 && var.ebs_volume_size_gb <= 200
    error_message = "O volume EBS deve ter entre 8 GB e 200 GB."
  }
}

variable "wake_pin" {
  description = "PIN ou senha exigida no painel web para ligar o servidor sob demanda (mínimo 4 caracteres)"
  type        = string
  sensitive   = true

  validation {
    condition     = length(trimspace(var.wake_pin)) >= 4
    error_message = "Defina um wake_pin com pelo menos 4 caracteres."
  }
}

variable "idle_minutes_before_shutdown" {
  description = "Minutos consecutivos sem clientes conectados no TS6 antes de desligar automaticamente"
  type        = number
  default     = 30

  validation {
    condition     = var.idle_minutes_before_shutdown >= 10
    error_message = "O tempo ocioso antes do desligamento deve ser de pelo menos 10 minutos."
  }
}

variable "boot_grace_minutes" {
  description = "Janela mínima (em minutos) que o servidor permanece ligado após iniciar"
  type        = number
  default     = 20

  validation {
    condition     = var.boot_grace_minutes >= 5
    error_message = "A janela de carência pós-boot deve ser de pelo menos 5 minutos."
  }
}

variable "duckdns_domain" {
  description = "Subdomínio do DuckDNS (ex: 'meuts6' ou 'meuts6.duckdns.org'). Deixe vazio para desativar."
  type        = string
  default     = ""
}

variable "duckdns_token" {
  description = "Token da sua conta DuckDNS (necessário se duckdns_domain estiver preenchido)"
  type        = string
  default     = ""
  sensitive   = true
}

variable "budget_alert_email" {
  description = "E-mail opcional para receber alerta do AWS Budgets caso o consumo mensal passe do limite"
  type        = string
  default     = ""
}

variable "budget_limit_usd" {
  description = "Limite mensal em USD para envio de alerta por e-mail no AWS Budgets"
  type        = string
  default     = "30.0"
}

locals {
  duckdns_clean     = trimsuffix(trimprefix(trimprefix(trimspace(lower(var.duckdns_domain)), "https://"), "http://"), "/")
  duckdns_subdomain = trimsuffix(local.duckdns_clean, ".duckdns.org")
  duckdns_fqdn      = local.duckdns_subdomain != "" ? "${local.duckdns_subdomain}.duckdns.org" : ""
  duckdns_enabled   = local.duckdns_subdomain != "" && trimspace(var.duckdns_token) != ""
}
