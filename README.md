# TeamSpeak 6 On-Demand AWS Server (Terraform)

Infraestrutura **Infrastructure-as-Code (Terraform)** para hospedar um servidor **TeamSpeak 6 (TS6)** sob demanda na AWS (otimizado para baixa latência em `sa-east-1` — São Paulo), com painel web serverless para acionamento remoto e desligamento automático quando ocioso.

## Principais Recursos

- **Wake-on-Demand Serverless (`AWS Lambda Function URL`):** Painel web HTTPS responsivo protegido por PIN (armazenado apenas como hash SHA-256 com `hmac.compare_digest`, atraso anti-brute-force e headers HTTP de segurança), além de botão de conexão rápida via IP direto (`ts3server://`).
- **Desligamento Automático Inteligente (`Auto-Shutdown`):** Timer `systemd` interno na EC2 que analisa o fluxo bidirecional de pacotes UDP do container TeamSpeak 6 a cada 5 minutos (ignorando varreduras da internet) e desliga a instância (`stopped`) após ficar vazia pelo tempo configurado — zerando o custo de CPU e de IPv4 público.
- **Endereço Fixo sem Custo de Elastic IP:** Serviço `ts6-ddns.service` atualiza automaticamente um subdomínio **DuckDNS** a cada inicialização + regra `TCP RST` imediata na porta `41144/tcp` (TSDNS) para conexão instantânea por domínio.
- **Segurança & Hardening:**
  - Sem porta SSH (`22/tcp`) nem ServerQuery (`10022/tcp` / `10080/tcp`) expostas na internet — acesso administrativo via **AWS Systems Manager (SSM Session Manager)**.
  - Isolamento IMDSv2 (`http_tokens = "required"` e `http_put_response_hop_limit = 1` bloqueando containers em bridge de acessarem metadados IAM da EC2).
  - Container Docker não-root blindado com `--cap-drop ALL`, `--security-opt no-new-privileges:true`, `--pids-limit 256` e rotação de logs.
  - Volume SSD EBS `gp3` criptografado preservando canais, ícones, banco de dados e permissões entre ciclos de `stop`/`start`.

## Estrutura do Repositório

```text
.
├── versions.tf              # Requisitos de versão do Terraform e providers AWS/Archive
├── variables.tf             # Variáveis de entrada e validações
├── terraform.tfvars.example # Modelo de configuração local (copie para terraform.tfvars)
├── network.tf               # VPC, Subnet pública, Internet Gateway e Security Group
├── iam.tf                   # Roles IAM de mínimo privilégio para EC2 (SSM) e Lambda
├── ec2.tf                   # Seleção automática de arquitetura AMI (AL2023) e instância EC2
├── lambda.tf                # Empacotamento, Lambda ARM64, Function URL e retenção de logs
├── budget.tf                # Alerta mensal opcional via AWS Budgets
├── outputs.tf               # URLs, endereço de conexão e comandos úteis AWS CLI
├── lambda/
│   └── wake_panel.py        # Código da função Lambda (painel HTML + API JSON)
└── templates/
    └── user_data.sh.tftpl   # Script de bootstrap da instância EC2
```

## Pré-requisitos

- [Terraform](https://developer.hashicorp.com/terraform/install) `>= 1.10.0`
- [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) autenticado (`aws configure`) + `session-manager-plugin`
- *(Opcional)* Subdomínio e token gratuitos no [DuckDNS](https://www.duckdns.org/)

## Como Usar

1. **Configure suas variáveis locais:**
   ```bash
   cp terraform.tfvars.example terraform.tfvars
   chmod 600 terraform.tfvars
   ```
   Edite `terraform.tfvars` definindo seu `wake_pin` e (opcionalmente) `duckdns_domain`, `duckdns_token` e `budget_alert_email`.

2. **Inicialize e aplique o Terraform:**
   ```bash
   terraform init
   terraform apply
   ```

3. **Recupere a chave inicial de Server Admin (~60s após o primeiro boot):**
   Execute o comando exibido no output `get_admin_key_command`, conecte no servidor pelo cliente **TeamSpeak 6** e aplique o token em *Use Privilege Key*.

## Destruição dos Recursos

Caso deseje encerrar permanentemente toda a infraestrutura (apagando o volume EBS e os canais):
```bash
terraform destroy
```
