# 📄 10 · Cheat Sheet — Serviço em uma frase

Revise este arquivo **todos os dias** nas últimas 2 semanas.

## Computação
| Serviço | Uma frase |
|---------|-----------|
| EC2 | Servidor virtual (IaaS) |
| Lambda | Código por evento, serverless, ≤ 15 min |
| ECS | Orquestrador de containers AWS |
| EKS | Kubernetes gerenciado |
| Fargate | Containers sem servidor |
| ECR | Registro de imagens Docker |
| Elastic Beanstalk | PaaS: envie código, AWS monta a infra |
| Lightsail | VPS simples, preço fixo |
| Batch | Jobs em lote em escala |
| Outposts | Hardware AWS no seu DC |
| Auto Scaling | Escala instâncias automaticamente |
| ELB | Distribui tráfego (ALB L7, NLB L4, GWLB) |

## Armazenamento
| Serviço | Uma frase |
|---------|-----------|
| S3 | Objetos, 11 noves, buckets globais únicos |
| S3 Glacier | Arquivo de baixo custo |
| EBS | Disco (bloco) da EC2, por AZ |
| EFS | NFS compartilhado Linux, multi-AZ |
| FSx | Sistemas de arquivos gerenciados (Windows, Lustre…) |
| Storage Gateway | Ponte híbrida on-prem ↔ AWS |
| Snow Family | Transferência física offline |
| DataSync | Transferência online automatizada |
| AWS Backup | Backup centralizado |

## Banco de dados
| Serviço | Uma frase |
|---------|-----------|
| RDS | SQL gerenciado (MySQL, PG, Oracle, SQL Server, MariaDB) |
| Aurora | SQL nativo de nuvem, 6 cópias/3 AZs |
| DynamoDB | NoSQL serverless chave-valor |
| ElastiCache | Cache em memória (Redis/Memcached) |
| Redshift | Data warehouse colunar |
| DocumentDB | Compatível MongoDB |
| Neptune | Grafo |
| Timestream | Séries temporais |
| DMS | Migra bancos |
| SCT | Converte esquemas |

## Redes
| Serviço | Uma frase |
|---------|-----------|
| VPC | Rede virtual isolada |
| IGW | Porta VPC ↔ internet |
| NAT Gateway | Saída para internet de sub-rede privada |
| Security Group | Firewall stateful da instância |
| NACL | Firewall stateless da sub-rede |
| VPC Peering | Liga 2 VPCs |
| Transit Gateway | Hub central de VPCs |
| VPN | Túnel criptografado pela internet |
| Direct Connect | Link privado dedicado |
| Route 53 | DNS + roteamento |
| CloudFront | CDN (cache na borda) |
| Global Accelerator | IPs anycast, rede AWS |
| API Gateway | Frente de APIs |
| PrivateLink / Endpoints | Acesso privado a serviços |

## Segurança
| Serviço | Uma frase |
|---------|-----------|
| IAM | Identidade e permissões (global, grátis) |
| IAM Identity Center | SSO multi-conta |
| Cognito | Login de usuários finais de apps |
| Organizations / SCP | Multi-conta / limites de permissão |
| KMS | Chaves de criptografia |
| CloudHSM | HSM dedicado |
| Secrets Manager | Segredos com rotação |
| ACM | Certificados SSL/TLS |
| Shield | Anti-DDoS |
| WAF | Firewall de aplicação web |
| Firewall Manager | Regras centralizadas |
| GuardDuty | Detecção de ameaças (ML) |
| Inspector | Vulnerabilidades |
| Macie | Dados sensíveis no S3 |
| Security Hub | Painel central de segurança |
| Detective | Causa raiz |
| Artifact | Relatórios de conformidade |
| CloudTrail | Auditoria de API |
| Config | Histórico e conformidade de configuração |

## Gestão / Custos
| Serviço | Uma frase |
|---------|-----------|
| CloudWatch | Métricas, logs, alarmes |
| CloudFormation | IaC |
| Systems Manager | Operação de frotas |
| Trusted Advisor | Melhores práticas (6 categorias) |
| Health Dashboard | Saúde de serviços/conta |
| Service Catalog | Produtos aprovados |
| Control Tower | Landing zone |
| Pricing Calculator | Estimar custo |
| Cost Explorer | Analisar custo |
| Budgets | Alertas de orçamento |
| CUR | Relatório detalhado |

## Integração / Analytics / ML
| Serviço | Uma frase |
|---------|-----------|
| SQS | Fila |
| SNS | Pub/Sub, notificações |
| EventBridge | Barramento de eventos |
| Step Functions | Workflows |
| Athena | SQL no S3 |
| Kinesis | Streaming |
| Glue | ETL |
| EMR | Hadoop/Spark |
| QuickSight | BI |
| SageMaker | Construir/treinar ML |
| Bedrock | IA generativa |
| Rekognition | Imagem/vídeo |
| Comprehend | NLP |
| Polly | Texto → voz |
| Transcribe | Voz → texto |
| Translate | Tradução |
| Lex | Chatbot |
| Textract | OCR de documentos |
| Kendra | Busca inteligente |

---

## 🧠 Números e fatos para decorar

| Fato | Valor |
|------|-------|
| Nota mínima | 700/1000 |
| Questões / tempo | 65 / 90 min |
| Durabilidade S3 | 11 noves (99,999999999%) |
| Tamanho máx. objeto S3 | 5 TB |
| Tempo máx. Lambda | 15 min |
| Desconto Spot | até 90% |
| Desconto RI / SP | até 72% |
| Aviso de interrupção Spot | 2 minutos |
| Aurora cópias | 6 cópias em 3 AZs |
| Aurora réplicas leitura | até 15 |
| Backup RDS retenção | até 35 dias |
| Pilares Well-Architected | 6 |
| Vantagens da nuvem | 6 |
| Perspectivas CAF | 6 |
| Rs de migração | 7 |
| Planos de suporte | 5 (Basic, Developer, Business, Ent. On-Ramp, Enterprise) |
| Categorias Trusted Advisor | 6 |
| Glacier Deep Archive recuperação | 12–48 h |
| CloudTrail histórico padrão | 90 dias |

## ⚠️ Pegadinhas clássicas

1. **Multi-AZ ≠ Read Replica** (HA × leitura).
2. **SG é stateful / NACL é stateless.**
3. **Security Hub agrega**, não detecta por si; **GuardDuty detecta**.
4. **CloudTrail = auditoria**, **CloudWatch = desempenho**.
5. **Região** escolhida por conformidade, latência, serviços e **preço**.
6. **AZ pode ter vários datacenters**; **Edge Location ≠ AZ**.
7. **IAM é global**; **S3 buckets são criados em uma Região, mas o nome é global**.
8. **Dedicated Host (licenças/BYOL) ≠ Dedicated Instance**.
9. **EBS persistente vs Instance Store efêmero.**
10. **Shield Standard grátis e automático**; Advanced pago.
11. **Reservar não é só EC2**: RDS, ElastiCache, Redshift, DynamoDB (capacity) também.
12. **Root user**: use só para tarefas que exigem root.
13. **Transferência de entrada grátis**; saída cobrada.
14. **Cost Explorer ≠ Budgets ≠ Pricing Calculator.**
15. **Conformidade AWS não = conformidade do cliente.**
