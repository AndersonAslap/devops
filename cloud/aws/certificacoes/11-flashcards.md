# 🃏 11 · Flashcards

**Como usar:** cubra a coluna "Resposta" (ou use o formato `pergunta;resposta` do bloco CSV no final para importar no **Anki**), responda em voz alta e só então confira. Reveja os que errou em 1, 3 e 7 dias.

## Conceitos de nuvem
| # | Pergunta | Resposta |
|---|----------|----------|
| 1 | Cite as 6 vantagens da nuvem | Despesa variável; economia de escala; parar de adivinhar capacidade; velocidade/agilidade; sem manter datacenters; global em minutos |
| 2 | CapEx × OpEx na nuvem? | Troca investimento fixo (CapEx) por despesa variável (OpEx) |
| 3 | O que é uma Região? | Localização geográfica com múltiplas AZs |
| 4 | O que é uma AZ? | Um ou mais datacenters isolados em uma Região, ligados por baixa latência |
| 5 | Para que servem Edge Locations? | Cache (CloudFront) e DNS (Route 53) perto do usuário |
| 6 | Como obter alta disponibilidade? | Distribuir em múltiplas AZs |
| 7 | Como escolher uma Região? | Conformidade, latência, serviços disponíveis, preço |
| 8 | Quais os 6 pilares Well-Architected? | Excelência Operacional, Segurança, Confiabilidade, Eficiência de Desempenho, Otimização de Custos, Sustentabilidade |
| 9 | Quais as 6 perspectivas do CAF? | Negócios, Pessoas, Governança, Plataforma, Segurança, Operações |
| 10 | Quais os 7 Rs de migração? | Retire, Retain, Rehost, Relocate, Repurchase, Replatform, Refactor |
| 11 | Rehost significa? | Lift-and-shift sem alterações |
| 12 | Replatform significa? | Pequenos ajustes (ex.: BD próprio → RDS) |
| 13 | Refactor significa? | Reescrever como cloud-native |
| 14 | Diferença entre elasticidade e escalabilidade? | Elasticidade = escala automática p/ cima e p/ baixo conforme demanda |
| 15 | IaaS, PaaS, SaaS: exemplo AWS de cada | EC2 / Elastic Beanstalk (ou RDS) / Amazon Connect, WorkMail |
| 16 | O que é nuvem híbrida? | Combina on-premises e nuvem (VPN, Direct Connect, Outposts) |
| 17 | O que é Outposts? | Infraestrutura AWS dentro do seu datacenter |
| 18 | Ferramenta para revisar arquitetura contra os pilares? | AWS Well-Architected Tool |
| 19 | O que é TCO? | Custo total de propriedade (inclui energia, pessoal, espaço, hardware) |
| 20 | O que são Local Zones? | Extensão de Região perto de grandes cidades, baixa latência |

## Segurança
| # | Pergunta | Resposta |
|---|----------|----------|
| 21 | Responsabilidade da AWS? | Segurança **da** nuvem: hardware, datacenters, rede física, hypervisor |
| 22 | Responsabilidade do cliente? | Segurança **na** nuvem: dados, IAM, SO convidado, firewall, criptografia, configuração |
| 23 | Quem aplica patches no SO de uma EC2? | O cliente |
| 24 | Quem aplica patches no SO de um RDS? | A AWS |
| 25 | O que é um controle herdado? | Controle que o cliente herda da AWS (ex.: segurança física) |
| 26 | Exemplos de controles compartilhados? | Patching, gestão de configuração, treinamento |
| 27 | IAM é regional ou global? | Global |
| 28 | Quanto custa o IAM? | Gratuito |
| 29 | O que é uma IAM Role? | Identidade assumível com credenciais temporárias |
| 30 | Quando usar role em vez de access key? | Quando serviços/instâncias precisam acessar recursos (ex.: EC2 → S3) |
| 31 | Princípio fundamental de permissões? | Menor privilégio |
| 32 | Deny explícito vs Allow? | Deny sempre vence |
| 33 | Como proteger o root user? | MFA, sem access keys, uso mínimo |
| 34 | Cite 3 tarefas exclusivas do root | Fechar a conta; alterar plano de suporte; alterar dados da conta/e-mail root; restaurar permissões IAM |
| 35 | O que é MFA? | Segundo fator de autenticação |
| 36 | O que é IAM Identity Center? | SSO centralizado para múltiplas contas e apps |
| 37 | O que é Cognito? | Autenticação/cadastro de usuários finais de apps |
| 38 | O que são SCPs? | Políticas do Organizations que limitam permissões máximas das contas |
| 39 | Serviço anti-DDoS grátis e automático? | Shield Standard |
| 40 | Firewall de aplicação web (SQLi, XSS)? | AWS WAF |
| 41 | Detecção de ameaças com ML (CloudTrail, Flow Logs, DNS)? | GuardDuty |
| 42 | Varredura de vulnerabilidades em EC2/ECR/Lambda? | Inspector |
| 43 | Descobrir PII no S3? | Macie |
| 44 | Agregar achados de segurança em um painel? | Security Hub |
| 45 | Investigar causa raiz de incidentes? | Detective |
| 46 | Gerenciar chaves de criptografia? | KMS |
| 47 | HSM dedicado, você controla as chaves? | CloudHSM |
| 48 | Armazenar e rotacionar senhas de BD? | Secrets Manager |
| 49 | Provisionar certificados SSL/TLS? | ACM |
| 50 | Baixar relatórios SOC/ISO/PCI? | AWS Artifact |
| 51 | Quem chamou qual API e quando? | CloudTrail |
| 52 | Métricas e alarmes de desempenho? | CloudWatch |
| 53 | Histórico de configuração e conformidade de recursos? | AWS Config |
| 54 | Gerenciar regras de WAF em várias contas? | Firewall Manager |
| 55 | Security Group: stateful ou stateless? | Stateful |
| 56 | NACL: stateful ou stateless? | Stateless (regras allow e deny) |
| 57 | SG permite regras deny? | Não, só allow |
| 58 | Onde se aplica NACL? | Sub-rede |
| 59 | Criptografia em repouso e em trânsito: ferramentas? | KMS (repouso); TLS/ACM/VPN (trânsito) |
| 60 | Pen test sem aprovação prévia? | Permitido nos serviços da lista oficial (EC2, RDS, Lambda…); DoS proibido |

## Computação
| # | Pergunta | Resposta |
|---|----------|----------|
| 61 | Opção de compra mais barata p/ carga tolerante a falhas? | Spot (até 90%) |
| 62 | Aviso antes da interrupção de Spot? | 2 minutos |
| 63 | Carga estável 1–3 anos? | Reserved Instances / Savings Plans |
| 64 | Carga imprevisível e curta? | On-Demand |
| 65 | Licença por soquete/núcleo físico (BYOL)? | Dedicated Host |
| 66 | Reservar capacidade em uma AZ sem desconto? | On-Demand Capacity Reservation |
| 67 | Família para RAM alta? | Memory optimized (R, X) |
| 68 | Família para CPU alta? | Compute optimized (C) |
| 69 | Família para GPU / ML? | Accelerated computing (P, G) |
| 70 | O que é uma AMI? | Imagem (SO + software) para iniciar instâncias |
| 71 | O que é Auto Scaling? | Ajusta nº de instâncias automaticamente (elasticidade) |
| 72 | ALB opera em qual camada? | 7 (HTTP/HTTPS) |
| 73 | NLB opera em qual camada? | 4 (TCP/UDP), ultra desempenho |
| 74 | Limite de execução do Lambda? | 15 minutos |
| 75 | Como se paga o Lambda? | Invocações + duração/memória |
| 76 | Containers sem gerenciar servidores? | Fargate |
| 77 | Kubernetes gerenciado? | EKS |
| 78 | Registro de imagens? | ECR |
| 79 | PaaS: enviar código e a AWS monta a infra? | Elastic Beanstalk |
| 80 | VPS simples com preço previsível? | Lightsail |

## Armazenamento e banco de dados
| # | Pergunta | Resposta |
|---|----------|----------|
| 81 | Durabilidade do S3? | 99,999999999% (11 noves) |
| 82 | S3 para acesso imprevisível? | Intelligent-Tiering |
| 83 | S3 mais barato para arquivo longo prazo? | Glacier Deep Archive |
| 84 | S3 de 1 AZ só? | One Zone-IA |
| 85 | Proteção contra exclusão acidental no S3? | Versionamento (+ MFA Delete) |
| 86 | Automatizar movimentação entre classes? | Lifecycle policies |
| 87 | WORM no S3? | Object Lock / Glacier Vault Lock |
| 88 | EBS: bloco, arquivo ou objeto? | Bloco |
| 89 | EBS vive em Região ou AZ? | AZ |
| 90 | Backup do EBS? | Snapshots (incrementais, armazenados no S3) |
| 91 | Armazenamento efêmero no host? | Instance Store |
| 92 | Sistema de arquivos NFS compartilhado Linux? | EFS |
| 93 | Sistema de arquivos Windows (SMB, AD)? | FSx for Windows File Server |
| 94 | Transferir petabytes offline? | Snow Family |
| 95 | Ponte híbrida (arquivos/volumes/fitas)? | Storage Gateway |
| 96 | Backup centralizado? | AWS Backup |
| 97 | Multi-AZ no RDS serve para? | Alta disponibilidade/failover |
| 98 | Read Replica serve para? | Escalar leitura |
| 99 | Aurora: cópias/AZs? | 6 cópias em 3 AZs |
| 100 | NoSQL serverless chave-valor? | DynamoDB |
| 101 | Cache em memória do DynamoDB? | DAX |
| 102 | Cache Redis/Memcached gerenciado? | ElastiCache |
| 103 | Data warehouse? | Redshift |
| 104 | Banco de grafo? | Neptune |
| 105 | Compatível com MongoDB? | DocumentDB |
| 106 | Migrar BD com mínimo downtime? | DMS |
| 107 | Converter esquema heterogêneo? | SCT |

## Redes, integração, analytics, ML
| # | Pergunta | Resposta |
|---|----------|----------|
| 108 | Sub-rede pública tem rota para…? | Internet Gateway |
| 109 | Instância privada precisa de internet de saída? | NAT Gateway |
| 110 | Acesso privado ao S3 sem internet? | VPC Gateway Endpoint |
| 111 | Conectar muitas VPCs/on-prem em hub? | Transit Gateway |
| 112 | VPN × Direct Connect? | VPN: criptografado sobre internet; DX: link privado dedicado |
| 113 | Route 53: roteamento por menor latência? | Latency-based |
| 114 | Route 53: DR ativo/passivo? | Failover |
| 115 | CDN? | CloudFront |
| 116 | IPs anycast estáticos, rede global AWS? | Global Accelerator |
| 117 | Frente de API REST/HTTP/WebSocket? | API Gateway |
| 118 | Fila de mensagens? | SQS |
| 119 | Notificações pub/sub? | SNS |
| 120 | Barramento de eventos/cron? | EventBridge |
| 121 | Orquestrar workflows? | Step Functions |
| 122 | SQL em arquivos do S3? | Athena |
| 123 | Streaming de dados em tempo real? | Kinesis |
| 124 | ETL serverless + catálogo? | Glue |
| 125 | Dashboards de BI? | QuickSight |
| 126 | Hadoop/Spark gerenciado? | EMR |
| 127 | Construir/treinar modelos de ML? | SageMaker |
| 128 | Modelos de fundação (GenAI) via API? | Bedrock |
| 129 | Analisar imagens/vídeos? | Rekognition |
| 130 | Sentimento em texto? | Comprehend |
| 131 | Texto → fala? | Polly |
| 132 | Fala → texto? | Transcribe |
| 133 | Tradução? | Translate |
| 134 | Chatbot? | Lex |
| 135 | Extrair dados de documentos escaneados? | Textract |
| 136 | Busca corporativa inteligente? | Kendra |
| 137 | Recomendações personalizadas? | Personalize |

## Custos e suporte
| # | Pergunta | Resposta |
|---|----------|----------|
| 138 | Estimar custo antes de implantar? | Pricing Calculator |
| 139 | Analisar custos históricos/prever? | Cost Explorer |
| 140 | Alertas de orçamento? | AWS Budgets |
| 141 | Relatório de custo mais detalhado? | Cost and Usage Report |
| 142 | Detectar gastos anômalos? | Cost Anomaly Detection |
| 143 | Rastrear custo por projeto? | Cost allocation tags |
| 144 | Benefícios do Organizations? | Fatura consolidada, desconto por volume, SCPs, compartilhamento de RIs |
| 145 | Transferência de entrada? | Gratuita |
| 146 | Transferência de saída para a internet? | Cobrada |
| 147 | Tipos de Free Tier? | Always Free, 12 meses, trials |
| 148 | Plano de suporte grátis? | Basic |
| 149 | Suporte só por e-mail em horário comercial? | Developer |
| 150 | Suporte 24/7 + todos os checks do Trusted Advisor? | Business (e acima) |
| 151 | TAM dedicado e Concierge? | Enterprise |
| 152 | Pool de TAMs? | Enterprise On-Ramp |
| 153 | Categorias do Trusted Advisor? | Custo, Desempenho, Segurança, Tolerância a falhas, Limites de serviço, Excelência operacional |
| 154 | Consultoria paga da própria AWS? | Professional Services |
| 155 | Catálogo de software de terceiros? | AWS Marketplace |

---

## 📥 Importar no Anki (CSV `pergunta;resposta`)

Para importar rapidamente, gere o CSV a partir deste arquivo:

```bash
grep -E '^\| [0-9]+ \|' 11-flashcards.md \
  | awk -F'|' '{gsub(/^ +| +$/,"",$3); gsub(/^ +| +$/,"",$4); print $3 ";" $4}' > flashcards.csv
```
No Anki: *Arquivo → Importar → flashcards.csv*, separador `;`.
