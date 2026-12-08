# 🔐 03 · Segurança e Conformidade (Domínio 2 — 30%)

O domínio de **maior peso proporcional** por tópico. Dê atenção especial.

## 1. Modelo de responsabilidade compartilhada

```
┌─────────────────────────────────────────────────────────────┐
│        CLIENTE — segurança "NA" nuvem (IN the cloud)        │
│  Dados • Classificação • Criptografia • IAM • Firewall (SG) │
│  SO convidado/patches (EC2) • Aplicações • Configuração     │
│  Tráfego de rede • Credenciais                              │
├─────────────────────────────────────────────────────────────┤
│        AWS — segurança "DA" nuvem (OF the cloud)            │
│  Hardware • Datacenters • Rede física • Hypervisor          │
│  Regiões/AZs/Edge • Software dos serviços gerenciados       │
└─────────────────────────────────────────────────────────────┘
```

| Serviço | AWS cuida de | Você cuida de |
|---------|--------------|---------------|
| **EC2** (IaaS) | Hardware, hypervisor, rede física | SO convidado, patches, apps, SG, dados, IAM |
| **RDS** (gerenciado) | Hardware, SO, patches do BD, backups automáticos (infra) | Dados, SGs, usuários do BD, parâmetros, criptografia ativada |
| **S3** | Infra, durabilidade, disponibilidade | Permissões (bucket policy, ACL), criptografia, versionamento, dados |
| **Lambda** | SO, runtime, escala | Código, permissões IAM, dados |

**Controles compartilhados:** gerenciamento de patches (AWS: infra; você: SO/apps), gerenciamento de configuração, **conscientização e treinamento**.
**Controles herdados** (inherited): controles físicos e ambientais do datacenter.
**Específicos do cliente:** ex.: zoneamento de dados conforme sua área.

## 2. IAM — Identity and Access Management

Serviço **global** (não regional) e **gratuito**.

```mermaid
graph LR
    U[👤 Usuário IAM] -->|pertence a| G[👥 Grupo]
    G -->|anexa| P[📜 Política JSON]
    U -->|anexa| P
    R[🎭 Role] -->|anexa| P
    S[Serviço AWS / outra conta / federado] -->|assume| R
```

| Componente | O que é |
|------------|---------|
| **Root user** | Dono da conta, acesso total. **Proteja com MFA, não use no dia a dia, sem access keys** |
| **Usuário IAM** | Identidade de uma pessoa/app com credenciais de longo prazo |
| **Grupo** | Coleção de usuários (não contém grupos nem roles) |
| **Política (policy)** | Documento JSON com `Effect`, `Action`, `Resource`, `Condition` |
| **Role** | Identidade **assumível** com credenciais **temporárias** (STS); sem senha |
| **MFA** | 2º fator (app virtual, chave U2F/FIDO, token de hardware) |
| **Access keys** | Acesso programático (CLI/SDK). Rotacione; nunca no código |

### Boas práticas IAM
1. **Menor privilégio**.
2. **MFA** para root e usuários privilegiados.
3. Use **roles** para serviços (ex.: EC2 acessando S3), não access keys.
4. **Não compartilhe** credenciais.
5. **Política de senha** forte e rotação.
6. Use **grupos** para atribuir permissões.
7. Monitore com **CloudTrail**, **IAM Access Analyzer**, **Credential Report**, **Access Advisor**.

### Tarefas que SÓ o root faz (clássico de prova)
- Alterar configurações da conta (nome, e-mail, senha do root)
- **Fechar** a conta AWS
- Restaurar permissões de usuário IAM (cenário de lockout total)
- Alterar o plano de suporte
- Ativar acesso IAM ao Billing (inicial)
- Registrar-se como vendedor no Marketplace

### Estrutura de uma política
```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::meu-bucket/*"
  }]
}
```
Negação explícita (`Deny`) **sempre vence**.

### Serviços de identidade relacionados
| Serviço | Uso |
|---------|-----|
| **IAM Identity Center** (ex-AWS SSO) | Login único (SSO) para várias contas/apps; integra com AD |
| **AWS Organizations** | Gerencia várias contas, faturamento consolidado, **SCPs** |
| **SCP** (Service Control Policy) | "Guard rails" que limitam o que contas podem fazer (não concede permissão, só limita) |
| **Amazon Cognito** | Login/cadastro de usuários finais de apps web/mobile |
| **AWS Directory Service** | Active Directory gerenciado |
| **AWS STS** | Credenciais temporárias |
| **AWS Control Tower** | Landing zone multi-conta com guardrails prontos |
| **AWS RAM** | Compartilhar recursos entre contas |

## 3. Serviços de segurança — guia por problema

```mermaid
flowchart TD
    Q{Qual o objetivo?}
    Q -->|Proteger contra DDoS| SH[AWS Shield]
    Q -->|Filtrar tráfego web: SQLi/XSS| WAF[AWS WAF]
    Q -->|Detectar ameaças e atividade suspeita| GD[Amazon GuardDuty]
    Q -->|Achar vulnerabilidades em EC2/ECR/Lambda| IN[Amazon Inspector]
    Q -->|Achar dados sensíveis PII no S3| MA[Amazon Macie]
    Q -->|Painel único de alertas de segurança| SHUB[AWS Security Hub]
    Q -->|Investigar a causa raiz de incidentes| DET[Amazon Detective]
    Q -->|Chaves de criptografia| KMS[AWS KMS]
    Q -->|HSM dedicado| HSM[AWS CloudHSM]
    Q -->|Guardar/rotacionar segredos| SM[Secrets Manager]
    Q -->|Certificados SSL/TLS| ACM[AWS Certificate Manager]
    Q -->|Relatórios de conformidade| ART[AWS Artifact]
    Q -->|Auditar chamadas de API| CT[AWS CloudTrail]
    Q -->|Histórico de config e conformidade de recursos| CFG[AWS Config]
```

| Serviço | Função em uma linha | Pegadinha |
|---------|---------------------|-----------|
| **Shield Standard** | Proteção DDoS camadas 3/4 **automática e gratuita** | Advanced é pago (proteção extra, equipe DRT, cobertura de custos de pico) |
| **WAF** | Firewall de **aplicação web** (camada 7): regras contra SQL injection, XSS, bloqueio por IP/geo | Fica em CloudFront, ALB, API Gateway |
| **Firewall Manager** | Gerencia regras de WAF/Shield/SGs **centralmente** em várias contas | Requer Organizations |
| **Network Firewall** | Firewall de rede gerenciado para VPCs | — |
| **GuardDuty** | Detecção de ameaças com ML analisando CloudTrail, VPC Flow Logs, DNS | **Inteligente/ML = GuardDuty** |
| **Inspector** | Varredura **automatizada de vulnerabilidades** (EC2, ECR, Lambda) | — |
| **Macie** | ML para descobrir/proteger **dados sensíveis (PII) no S3** | — |
| **Security Hub** | Visão **agregada** de achados (GuardDuty, Inspector, Macie…) + checagens de padrões | — |
| **Detective** | Análise **causa raiz** de achados de segurança | — |
| **KMS** | Cria e gerencia **chaves de criptografia**; integrado a S3, EBS, RDS… | Multi-tenant |
| **CloudHSM** | **HSM dedicado** (hardware), você controla as chaves; FIPS 140-2 nível 3 | Mais controle/compliance |
| **Secrets Manager** | Armazena e **rotaciona** credenciais/segredos automaticamente | Parameter Store (SSM) é mais simples/barato, sem rotação nativa |
| **ACM** | Provisiona/gerencia certificados SSL/TLS (gratuitos p/ integrações) | — |
| **Artifact** | Portal de **relatórios de auditoria e acordos** (SOC, ISO, PCI, HIPAA BAA) | Self-service |
| **CloudTrail** | **Quem fez o quê, quando** (log de chamadas de API); habilitado por padrão (90 dias de histórico) | Auditoria/governança |
| **CloudWatch** | **Métricas, logs, alarmes** de desempenho | Monitoramento ≠ auditoria |
| **Config** | Registra **configurações** de recursos e avalia conformidade com regras | "Como estava configurado antes?" |
| **Audit Manager** | Coleta evidências continuamente para auditorias | — |
| **Security Lake** | Centraliza dados de segurança em data lake (formato OCSF) | — |
| **Trusted Advisor** | Recomendações em **custo, desempenho, segurança, tolerância a falhas, limites, excelência operacional** | Checks completos exigem Business+ |

### CloudTrail × CloudWatch × Config (clássico)
| | Pergunta que responde |
|---|---|
| **CloudTrail** | **Quem** chamou qual API e **quando**? |
| **CloudWatch** | **Como** está o desempenho agora? (CPU, memória custom, logs) |
| **Config** | **Como** o recurso estava configurado e está em **conformidade**? |

## 4. Segurança de rede (visão de Domínio 2)

| | **Security Group** | **Network ACL** |
|---|---|---|
| Nível | Instância/ENI | **Sub-rede** |
| Estado | **Stateful** (resposta automática liberada) | **Stateless** (regras entrada e saída separadas) |
| Regras | Somente **Allow** | **Allow e Deny** |
| Avaliação | Todas as regras | Em ordem numérica |
| Padrão | Nega entrada, permite saída | SG padrão da VPC permite tudo |

## 5. Criptografia

| Tipo | Quando | Como |
|------|--------|------|
| **Em repouso** (at rest) | Dados armazenados | KMS em S3, EBS, RDS, DynamoDB |
| **Em trânsito** (in transit) | Dados trafegando | TLS/SSL (ACM), VPN |
| **Server-side (SSE)** S3 | S3 criptografa | SSE-S3, SSE-KMS, SSE-C |
| **Client-side** | Você criptografa antes de enviar | — |

## 6. Conformidade e governança

- **AWS Compliance Programs**: SOC 1/2/3, ISO 27001, PCI DSS, HIPAA, GDPR, FedRAMP…
- **Artifact** → baixe relatórios; aceite acordos (BAA para HIPAA).
- **Conformidade é responsabilidade compartilhada** — certificações da AWS não tornam **sua** aplicação automaticamente conforme.
- **Teste de intrusão**: permitido **sem aprovação prévia** nos serviços da lista oficial (EC2, RDS, CloudFront, Lambda, API Gateway…); proibido DoS/DDoS e *simulated* DDoS fora de parceiros aprovados.
- **Relatório de abuso**: `abuse@amazonaws.com` / formulário de abuso.
- **AWS Health Dashboard**: status de serviços e eventos que afetam **sua** conta.
- **AWS Service Quotas**: ver/solicitar aumento de limites.

## 🔑 Resumo para a prova
- **Segurança DA nuvem = AWS; NA nuvem = você.**
- Root: MFA, sem uso rotineiro. Roles > access keys. **Deny explícito vence.**
- **GuardDuty** ameaças · **Inspector** vulnerabilidades · **Macie** PII · **Shield** DDoS · **WAF** web · **KMS** chaves · **Artifact** relatórios · **CloudTrail** auditoria API.
- **SG stateful/allow/instância**; **NACL stateless/allow+deny/sub-rede**.
