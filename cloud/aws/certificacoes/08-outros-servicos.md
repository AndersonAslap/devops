# 🧩 08 · Outros Serviços (Domínio 3)

## 1. Integração de aplicações (desacoplamento)

```mermaid
graph LR
    P[Produtor] -->|mensagem| SQS[(SQS fila)] -->|poll| C[Consumidor]
    PUB[Publicador] --> SNS((SNS tópico))
    SNS --> E1[📧 E-mail]
    SNS --> E2[📱 SMS]
    SNS --> E3[λ Lambda]
    SNS --> E4[(SQS)]
```

| Serviço | O que é | Modelo |
|---------|---------|--------|
| **Amazon SQS** | **Fila** de mensagens gerenciada; **desacopla** produtores/consumidores | **Pull** (consumidor busca); Standard (at-least-once) ou FIFO (ordem) |
| **Amazon SNS** | **Pub/Sub**: notificações push para e-mail, SMS, HTTP, Lambda, SQS | **Push**, um-para-muitos (**fan-out**) |
| **Amazon EventBridge** | **Barramento de eventos** serverless; reage a eventos de serviços AWS/SaaS/apps; agendamentos (cron) | Evento → regras → alvos |
| **AWS Step Functions** | **Orquestra workflows** visuais entre serviços (state machines) | Fluxos com etapas/condições |
| **Amazon MQ** | Message broker gerenciado (**ActiveMQ/RabbitMQ**) para migrar apps existentes | Protocolos padrão (AMQP, MQTT) |
| **AWS AppSync** | **GraphQL** gerenciado | — |
| **Amazon MSK** | **Kafka** gerenciado | Streaming |

**Dica:** SQS = **fila** (uma mensagem consumida por um consumidor). SNS = **tópico** (broadcast).

## 2. Análise de dados (Analytics)

| Serviço | Função |
|---------|--------|
| **Amazon Athena** | **SQL direto em arquivos no S3**, serverless, paga por TB escaneado |
| **Amazon Redshift** | Data warehouse |
| **Amazon EMR** | Clusters **Hadoop/Spark** gerenciados (big data) |
| **AWS Glue** | **ETL** serverless + **Data Catalog** |
| **Amazon Kinesis** | **Streaming em tempo real** (Data Streams, Firehose, Data Analytics/Managed Flink, Video Streams) |
| **Amazon QuickSight** | **BI / dashboards** com ML |
| **Amazon OpenSearch Service** | Busca e análise de logs (sucessor do Elasticsearch) |
| **AWS Lake Formation** | Cria e protege **data lakes** |
| **AWS Data Exchange** | Assinar/comprar **datasets de terceiros** |
| **Amazon DataZone** | Catálogo e governança de dados |

Fluxo típico:
```
Fontes → Kinesis (ingestão) → S3 (data lake) → Glue (ETL/catálogo) → Athena/Redshift (consulta) → QuickSight (visualização)
```

## 3. Inteligência artificial e Machine Learning

| Serviço | Função | Mnemônico |
|---------|--------|-----------|
| **Amazon SageMaker** | **Construir, treinar e implantar** modelos de ML | "Plataforma ML completa" |
| **Amazon Bedrock** | Acesso a **modelos de fundação (IA generativa)** via API | GenAI |
| **Amazon Q** | Assistente de IA generativa (negócios / desenvolvedores) | Assistente |
| **Amazon Rekognition** | Análise de **imagens e vídeos** (rostos, objetos) | 👁️ Visão |
| **Amazon Comprehend** | **NLP**: sentimento, entidades, idioma | 📝 Entender texto |
| **Amazon Lex** | **Chatbots** (conversação voz/texto, mesma tecnologia da Alexa) | 💬 Bot |
| **Amazon Polly** | **Texto → fala** | 🗣️ Falar |
| **Amazon Transcribe** | **Fala → texto** | 🎧 Transcrever |
| **Amazon Translate** | **Tradução** de texto | 🌍 Traduzir |
| **Amazon Textract** | **Extrai texto/dados** de documentos escaneados, formulários, tabelas (OCR+) | 📄 Extrair |
| **Amazon Kendra** | **Busca inteligente** corporativa | 🔎 |
| **Amazon Personalize** | **Recomendações** personalizadas | 🎯 |
| **Amazon Forecast** | Previsão de séries temporais | 📈 |
| **Amazon Augmented AI (A2I)** | Revisão humana de previsões de ML | 🧑‍⚖️ |
| **AWS DeepRacer / DeepLens** | Aprendizado de ML (carrinho / câmera) | 🎮 |

> **IA responsável:** conceitos de viés, transparência e explicabilidade (SageMaker Clarify) podem aparecer superficialmente.

## 4. Ferramentas para desenvolvedores

| Serviço | Função |
|---------|--------|
| **AWS CodeBuild** | Compila/testa código (build) |
| **AWS CodeDeploy** | Automatiza implantações (EC2, Lambda, on-prem) |
| **AWS CodePipeline** | **CI/CD** — orquestra build/test/deploy |
| **AWS CodeCommit** | Repositório Git (*fechado a novos clientes desde 2024*) |
| **AWS CodeArtifact** | Repositório de artefatos/dependências (npm, Maven, pip) |
| **AWS Cloud9** | IDE no navegador (*descontinuado para novos clientes*) |
| **AWS CloudShell** | Terminal no navegador, CLI pré-instalada |
| **AWS X-Ray** | **Rastreamento distribuído** / depuração de microsserviços |
| **AWS Amplify** | Desenvolver/hospedar apps web e mobile full-stack |
| **AWS CDK** | Define infra com **linguagens de programação** (gera CloudFormation) |
| **AWS CLI / SDKs / Console** | Formas de acessar a AWS (Console, CLI, SDK/API) |

### Formas de acessar a AWS
1. **Console de Gerenciamento** (web)
2. **CLI** (linha de comando)
3. **SDKs / API** (programático)

## 5. Gerenciamento e governança

| Serviço | Função |
|---------|--------|
| **Amazon CloudWatch** | Métricas, logs, alarmes, dashboards, eventos |
| **AWS CloudTrail** | Auditoria de chamadas de API |
| **AWS Config** | Inventário e conformidade de configuração |
| **AWS CloudFormation** | **Infraestrutura como código** (templates JSON/YAML), gratuito, paga só pelos recursos |
| **AWS Systems Manager** | Gerenciamento operacional de frotas (patching, Session Manager, Parameter Store, Run Command) |
| **AWS Organizations** | Multi-conta, faturamento consolidado, SCPs |
| **AWS Control Tower** | Landing zone multi-conta com guardrails |
| **AWS Service Catalog** | Catálogo de produtos aprovados (self-service governado) |
| **AWS Trusted Advisor** | Recomendações (custo, segurança, desempenho, tolerância a falhas, limites, excelência operacional) |
| **AWS Health Dashboard** | Saúde dos serviços e eventos da sua conta |
| **AWS Well-Architected Tool** | Revisões de arquitetura |
| **AWS License Manager** | Gerenciar licenças de software |
| **AWS Compute Optimizer** | Rightsizing com ML |
| **AWS Resource Groups & Tag Editor** | Agrupar e etiquetar recursos |
| **AWS Marketplace** | Catálogo digital de software de terceiros (cobrança na fatura AWS) |
| **AWS Support Center / re:Post** | Suporte e comunidade |

### CloudFormation × CDK × Elastic Beanstalk
- **CloudFormation**: você descreve a infra em template declarativo.
- **CDK**: você descreve em Python/TypeScript/Java e ele gera CloudFormation.
- **Beanstalk**: você só envia o código, ele monta a infra.

## 6. Migração e transferência

| Serviço | Função |
|---------|--------|
| **AWS Migration Hub** | Painel único para acompanhar migrações |
| **Application Discovery Service** | Inventário de servidores on-prem |
| **Application Migration Service (MGN)** | Rehost de servidores (lift-and-shift) |
| **AWS DMS / SCT** | Migração de bancos |
| **AWS Snow Family** | Transferência offline |
| **AWS DataSync** | Transferência online de arquivos |
| **AWS Transfer Family** | SFTP/FTP |
| **AWS Mainframe Modernization** | Migrar/modernizar mainframes |

## 7. Outros serviços de nicho (aparecem em opções)

| Serviço | Função |
|---------|--------|
| **Amazon Connect** | **Central de atendimento** (contact center) em nuvem |
| **Amazon WorkSpaces** | **Desktops virtuais** (VDI) |
| **Amazon AppStream 2.0** | Streaming de **aplicações** desktop |
| **Amazon SES** | Envio de **e-mail** em massa/transacional |
| **Amazon Pinpoint** | Campanhas de marketing multicanal |
| **AWS IoT Core** | Conectar dispositivos IoT |
| **AWS Ground Station** | Comunicação com satélites |
| **AWS Braket** | Computação quântica |
| **Amazon GameLift** | Hospedagem de servidores de jogos |
| **AWS Elemental MediaConvert** | Transcodificação de vídeo |
| **AWS Device Farm** | Testes de apps em dispositivos reais |
| **Amazon Chime** | Reuniões/videochamadas (*descontinuado*) |

## 🔑 Resumo para a prova
- **SQS fila · SNS notificação · EventBridge eventos · Step Functions workflow.**
- **Athena = SQL no S3 · Kinesis = streaming · Glue = ETL · QuickSight = BI · EMR = Hadoop/Spark.**
- **Rekognition imagem · Comprehend texto · Polly voz · Transcribe fala→texto · Translate · Lex bot · Textract documentos · SageMaker ML · Bedrock GenAI.**
- **CloudFormation = IaC · Systems Manager = operações · Trusted Advisor = boas práticas.**
