# 🧪 12 · Simulado — 60 questões

**Tempo sugerido:** 90 minutos. Responda **tudo**, depois confira. Clique em "Resposta" para ver o gabarito comentado.
Meta: **≥ 80%** (48/60) antes de agendar a prova. Questões de múltipla resposta indicam "(escolha duas)".

---

### 1. Qual é uma vantagem da computação em nuvem?
A) Aumentar despesas de capital B) Trocar despesas fixas por variáveis C) Comprar hardware antecipadamente D) Gerenciar datacenters
<details><summary>Resposta</summary>**B.** Troca CapEx por OpEx.</details>

### 2. Qual conceito descreve distribuir a aplicação em várias AZs?
A) Elasticidade B) Alta disponibilidade C) Agilidade D) Economia de escala
<details><summary>Resposta</summary>**B.** Multi-AZ → alta disponibilidade.</details>

### 3. Qual pilar do Well-Architected trata de "recuperar-se de falhas e atender à demanda"?
A) Segurança B) Confiabilidade C) Sustentabilidade D) Otimização de custos
<details><summary>Resposta</summary>**B.** Confiabilidade.</details>

### 4. Uma empresa migra uma VM para EC2 sem alterações. Qual estratégia?
A) Refactor B) Replatform C) Rehost D) Repurchase
<details><summary>Resposta</summary>**C.** Lift-and-shift = Rehost.</details>

### 5. Qual perspectiva do CAF foca em confidencialidade, integridade e disponibilidade?
A) Governança B) Segurança C) Operações D) Pessoas
<details><summary>Resposta</summary>**B.** Segurança.</details>

### 6. Qual é a melhor definição de Zona de Disponibilidade?
A) Uma cidade B) Um ou mais datacenters isolados em uma Região C) Um ponto de cache D) Um país
<details><summary>Resposta</summary>**B.**</details>

### 7. O que NÃO é fator para escolher uma Região?
A) Latência B) Preço C) Conformidade D) Cor do console
<details><summary>Resposta</summary>**D.** (Fatores: conformidade, latência, serviços, preço.)</details>

### 8. Quem é responsável por aplicar patches no SO convidado de uma EC2?
A) AWS B) O cliente C) Ambos igualmente, pela AWS D) Parceiro
<details><summary>Resposta</summary>**B.** Segurança NA nuvem = cliente.</details>

### 9. Qual item é responsabilidade da AWS?
A) Criptografar dados do cliente B) Configurar Security Groups C) Segurança física dos datacenters D) Gerenciar usuários IAM
<details><summary>Resposta</summary>**C.**</details>

### 10. Qual ação exige o usuário root?
A) Criar uma instância EC2 B) Fechar a conta AWS C) Criar bucket S3 D) Criar usuário IAM
<details><summary>Resposta</summary>**B.**</details>

### 11. Melhor prática para dar acesso a uma EC2 ler um bucket S3?
A) Colocar access keys na instância B) Usar IAM role C) Usar a senha root D) Tornar o bucket público
<details><summary>Resposta</summary>**B.** Roles → credenciais temporárias.</details>

### 12. Qual serviço detecta ameaças analisando CloudTrail, VPC Flow Logs e DNS?
A) Inspector B) Macie C) GuardDuty D) Shield
<details><summary>Resposta</summary>**C.**</details>

### 13. Qual serviço descobre dados sensíveis (PII) no S3?
A) Macie B) GuardDuty C) Config D) KMS
<details><summary>Resposta</summary>**A.**</details>

### 14. Qual serviço avalia vulnerabilidades em instâncias EC2 e imagens ECR?
A) Inspector B) Shield C) Detective D) Artifact
<details><summary>Resposta</summary>**A.**</details>

### 15. Onde baixar relatórios de conformidade (SOC, ISO)?
A) CloudTrail B) Artifact C) Config D) Trusted Advisor
<details><summary>Resposta</summary>**B.**</details>

### 16. Qual serviço registra chamadas de API na conta?
A) CloudWatch B) CloudTrail C) Config D) X-Ray
<details><summary>Resposta</summary>**B.**</details>

### 17. Protege aplicações web contra SQL injection e XSS:
A) Shield B) WAF C) NACL D) KMS
<details><summary>Resposta</summary>**B.**</details>

### 18. Proteção DDoS básica incluída sem custo:
A) Shield Standard B) Shield Advanced C) GuardDuty D) WAF
<details><summary>Resposta</summary>**A.**</details>

### 19. Qual afirmação sobre Security Groups é verdadeira?
A) Stateless B) Aplicam-se a sub-redes C) Permitem regras deny D) Stateful, só allow
<details><summary>Resposta</summary>**D.**</details>

### 20. Qual controla tráfego no nível de sub-rede com regras allow e deny?
A) Security Group B) NACL C) WAF D) IAM
<details><summary>Resposta</summary>**B.**</details>

### 21. Armazenar e rotacionar automaticamente credenciais de banco:
A) KMS B) Secrets Manager C) ACM D) IAM
<details><summary>Resposta</summary>**B.**</details>

### 22. Hardware dedicado para chaves de criptografia sob controle do cliente:
A) KMS B) CloudHSM C) Secrets Manager D) ACM
<details><summary>Resposta</summary>**B.**</details>

### 23. Gerenciar autenticação de usuários finais de um app móvel:
A) IAM B) Cognito C) Directory Service D) Organizations
<details><summary>Resposta</summary>**B.**</details>

### 24. Limitar centralmente permissões máximas de várias contas:
A) IAM policy B) SCP (Organizations) C) NACL D) Security Group
<details><summary>Resposta</summary>**B.**</details>

### 25. Qual opção EC2 é a mais barata para batch tolerante a interrupções?
A) On-Demand B) Spot C) Reserved D) Dedicated Host
<details><summary>Resposta</summary>**B.**</details>

### 26. Uso constante 24/7 durante 3 anos — melhor custo:
A) On-Demand B) Spot C) Reserved/Savings Plans D) Lambda
<details><summary>Resposta</summary>**C.**</details>

### 27. Licenças de software por soquete físico exigem:
A) Spot B) Dedicated Host C) Lambda D) Lightsail
<details><summary>Resposta</summary>**B.**</details>

### 28. Executar código em resposta a eventos sem gerenciar servidores:
A) EC2 B) Lambda C) Lightsail D) Batch
<details><summary>Resposta</summary>**B.**</details>

### 29. Executar containers sem gerenciar servidores:
A) ECS em EC2 B) Fargate C) EC2 D) ECR
<details><summary>Resposta</summary>**B.**</details>

### 30. Enviar o código e deixar a AWS provisionar a infra:
A) Elastic Beanstalk B) CloudFormation C) EC2 D) Outposts
<details><summary>Resposta</summary>**A.**</details>

### 31. Ajustar o número de instâncias automaticamente à demanda:
A) ELB B) Auto Scaling C) Route 53 D) CloudFront
<details><summary>Resposta</summary>**B.**</details>

### 32. Roteamento HTTP baseado em caminho de URL:
A) NLB B) ALB C) CLB D) Route 53 Geolocation
<details><summary>Resposta</summary>**B.**</details>

### 33. Arquivar dados por 10 anos ao menor custo:
A) S3 Standard B) S3 Standard-IA C) Glacier Deep Archive D) EBS
<details><summary>Resposta</summary>**C.**</details>

### 34. Padrão de acesso desconhecido ao S3, otimização automática de custo:
A) Standard-IA B) One Zone-IA C) Intelligent-Tiering D) Glacier
<details><summary>Resposta</summary>**C.**</details>

### 35. Volume de bloco persistente para uma instância EC2:
A) S3 B) EBS C) EFS D) Glacier
<details><summary>Resposta</summary>**B.**</details>

### 36. Sistema de arquivos NFS compartilhado por várias instâncias Linux:
A) EBS B) EFS C) Instance Store D) S3 Glacier
<details><summary>Resposta</summary>**B.**</details>

### 37. Mover 500 TB para a AWS com banda limitada:
A) VPN B) Snow Family C) CloudFront D) Direct Connect
<details><summary>Resposta</summary>**B.**</details>

### 38. Ligar um datacenter ao S3 como NFS/SMB local com cache:
A) DataSync B) Storage Gateway C) Snowcone D) Transfer Family
<details><summary>Resposta</summary>**B.**</details>

### 39. Qual serviço de banco é NoSQL e serverless com latência de ms?
A) RDS B) DynamoDB C) Redshift D) Aurora
<details><summary>Resposta</summary>**B.**</details>

### 40. Alta disponibilidade no RDS com failover automático:
A) Read Replica B) Multi-AZ C) Snapshot D) Aurora Serverless
<details><summary>Resposta</summary>**B.**</details>

### 41. Escalar apenas a leitura de um RDS:
A) Multi-AZ B) Read Replicas C) Reserved D) Backup
<details><summary>Resposta</summary>**B.**</details>

### 42. Data warehouse para analytics em petabytes:
A) DynamoDB B) Redshift C) ElastiCache D) Neptune
<details><summary>Resposta</summary>**B.**</details>

### 43. Cache em memória para reduzir carga no banco:
A) ElastiCache B) RDS C) Redshift D) S3
<details><summary>Resposta</summary>**A.**</details>

### 44. Migrar banco Oracle para Aurora com mínimo downtime:
A) DMS (+ SCT) B) Snowball C) DataSync D) CloudFormation
<details><summary>Resposta</summary>**A.** SCT converte esquema; DMS migra dados.</details>

### 45. Instância em sub-rede privada precisa baixar patches da internet:
A) Internet Gateway na sub-rede privada B) NAT Gateway C) VPC Peering D) Direct Connect
<details><summary>Resposta</summary>**B.**</details>

### 46. Conexão privada dedicada, sem passar pela internet:
A) Site-to-Site VPN B) Direct Connect C) CloudFront D) Route 53
<details><summary>Resposta</summary>**B.**</details>

### 47. Entregar conteúdo estático com baixa latência globalmente:
A) CloudFront B) VPC C) Direct Connect D) Outposts
<details><summary>Resposta</summary>**A.**</details>

### 48. Política do Route 53 para enviar usuários à Região de menor latência:
A) Weighted B) Latency C) Geolocation D) Failover
<details><summary>Resposta</summary>**B.**</details>

### 49. Desacoplar componentes usando fila:
A) SQS B) SNS C) Lambda D) CloudTrail
<details><summary>Resposta</summary>**A.**</details>

### 50. Enviar uma notificação para vários assinantes (e-mail, SMS, Lambda):
A) SQS B) SNS C) Kinesis D) Glue
<details><summary>Resposta</summary>**B.**</details>

### 51. Consultar dados no S3 com SQL sem servidor:
A) Athena B) Redshift C) RDS D) EMR
<details><summary>Resposta</summary>**A.**</details>

### 52. Converter fala em texto:
A) Polly B) Transcribe C) Lex D) Translate
<details><summary>Resposta</summary>**B.**</details>

### 53. Extrair texto e tabelas de documentos escaneados:
A) Rekognition B) Textract C) Comprehend D) Kendra
<details><summary>Resposta</summary>**B.**</details>

### 54. Provisionar infraestrutura via templates (IaC):
A) CloudFormation B) CloudTrail C) CloudWatch D) CloudFront
<details><summary>Resposta</summary>**A.**</details>

### 55. Estimar o custo de uma arquitetura antes de construí-la:
A) Cost Explorer B) Pricing Calculator C) Budgets D) CUR
<details><summary>Resposta</summary>**B.**</details>

### 56. Receber alerta quando o gasto previsto exceder um limite:
A) Budgets B) Pricing Calculator C) Artifact D) Config
<details><summary>Resposta</summary>**A.**</details>

### 57. Qual plano de suporte oferece TAM designado e Concierge?
A) Developer B) Business C) Enterprise D) Basic
<details><summary>Resposta</summary>**C.**</details>

### 58. (Escolha duas) Benefícios do faturamento consolidado no Organizations:
A) Fatura única B) Descontos por volume agregados C) Suporte grátis D) Sem cobrança de saída de dados E) Contas ilimitadas gratuitas de EC2
<details><summary>Resposta</summary>**A e B.**</details>

### 59. (Escolha duas) Quais custos são cobrados na AWS?
A) Transferência de entrada da internet B) Transferência de saída para a internet C) Computação D) Uso do IAM E) Shield Standard
<details><summary>Resposta</summary>**B e C.** Entrada, IAM e Shield Standard são gratuitos.</details>

### 60. (Escolha duas) Quais são princípios de arquitetura de nuvem recomendados?
A) Projetar para falhar B) Acoplar fortemente os componentes C) Desacoplar componentes D) Tratar servidores como insubstituíveis E) Provisionar para o pico fixo
<details><summary>Resposta</summary>**A e C.**</details>

---

## 📊 Pontuação

| Acertos | Avaliação |
|---------|-----------|
| 54–60 | 🟢 Pronto — agende a prova |
| 48–53 | 🟡 Quase — revise os erros e refaça em 3 dias |
| 36–47 | 🟠 Reforce os capítulos fracos + flashcards |
| < 36 | 🔴 Volte aos capítulos e refaça o simulado depois |

**Anote seus erros por domínio** para saber onde reforçar:

| Domínio | Questões | Acertos |
|---------|----------|---------|
| 1. Conceitos de nuvem | 1–7, 60 | |
| 2. Segurança | 8–24 | |
| 3. Tecnologia | 25–54 | |
| 4. Custos e suporte | 55–59 | |
