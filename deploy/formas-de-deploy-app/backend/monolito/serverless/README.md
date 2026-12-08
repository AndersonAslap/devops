# λ Monolito Serverless ("Lambdalith")

> Colocar **a API inteira em uma única função AWS Lambda**, atrás do **API Gateway**. O framework web de sempre (Express, FastAPI, Spring Boot, ASP.NET, Laravel…) continua roteando as requisições — um **adapter** traduz o evento do Lambda em uma requisição HTTP normal. Você paga **por requisição e por milissegundo**, e o custo ocioso é **zero**.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura do monolito serverless](arquitetura.svg)

---

## 1. Como funciona

### O modelo de execução do Lambda

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente
    participant G as API Gateway
    participant L as Lambda (serviço)
    participant E as Ambiente de execução (microVM)
    C->>G: GET /pedidos/42
    G->>L: Invoke(evento JSON)
    alt Não há ambiente livre (cold start)
        L->>E: cria microVM, baixa código, inicia runtime
        E->>E: executa código de inicialização (fora do handler)
    end
    L->>E: handler(evento)
    E-->>L: resposta
    L-->>G: { statusCode: 200, body }
    G-->>C: 200 JSON
    Note over E: Ambiente fica "quente" por alguns minutos<br/>e atende 1 requisição por vez
```

| Conceito | O que significa para o monolito |
|---|---|
| **1 requisição por ambiente** | 100 requisições simultâneas = 100 ambientes (concorrência) |
| **Cold start** | Primeira requisição de um ambiente novo é mais lenta (100 ms a vários segundos, dependendo do runtime e do tamanho) |
| **Limite de tempo** | Máximo de **15 minutos** por invocação; o API Gateway corta em **29 s** por padrão |
| **Payload** | Até 6 MB síncrono (API Gateway REST/HTTP: 10 MB) — uploads grandes vão direto ao S3 com URL pré-assinada |
| **Sem estado** | Memória e `/tmp` podem sumir a qualquer momento |
| **Escala** | Automática até a cota de concorrência da conta (padrão 1.000 por região, ampliável) |

### Como o framework roda dentro do Lambda (adapter)

```mermaid
flowchart LR
    EV["Evento do API Gateway<br/>(JSON)"] --> AD["Adapter<br/>Mangum · serverless-http ·<br/>Lambda Web Adapter · aws-serverless-java-container"]
    AD --> FW["Seu framework web<br/>(FastAPI / Express / Spring)"]
    FW --> R1["/usuarios"]
    FW --> R2["/pedidos"]
    FW --> R3["/pagamentos"]
```

| Linguagem | Adapter |
|---|---|
| Python (FastAPI/Flask/Django) | **Mangum** ou Lambda Web Adapter |
| Node.js (Express/Fastify/NestJS) | **serverless-http** / `@fastify/aws-lambda` |
| Java (Spring Boot) | **aws-serverless-java-container** + **SnapStart** (reduz cold start) |
| Qualquer (container) | **AWS Lambda Web Adapter** — roda o servidor HTTP original numa imagem |

### O problema do banco relacional

Cada ambiente Lambda abre suas conexões. 500 ambientes × pool de 5 = **2.500 conexões** → o banco cai. Soluções:

1. **RDS Proxy** — *pool* compartilhado entre os ambientes (recomendado com RDS/Aurora).
2. **Aurora Serverless v2 / Data API** — acesso via HTTP, sem conexão persistente.
3. **DynamoDB** — sem conexões, escala junto com o Lambda (exige modelagem diferente).
4. Pool **pequeno** por ambiente (1–2 conexões) e **concorrência reservada** para limitar ambientes.

---

## 2. Como fazer — passo a passo (AWS SAM)

### Passo 1 — Adaptar o código

**Python (FastAPI + Mangum):**

```python
# app.py
from fastapi import FastAPI
from mangum import Mangum

app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/pedidos/{pedido_id}")
def obter_pedido(pedido_id: int):
    return {"id": pedido_id}

handler = Mangum(app)          # ponto de entrada do Lambda
```

**Node.js (Express + serverless-http):**

```js
// lambda.js
const serverless = require("serverless-http");
const app = require("./app");      // o mesmo app Express de sempre
module.exports.handler = serverless(app);
```

> 💡 Mantenha também um `main` que sobe o servidor HTTP localmente — o mesmo código roda no laptop, em container ou no Lambda.

### Passo 2 — Template de infraestrutura

```yaml
# template.yaml (AWS SAM)
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31

Globals:
  Function:
    Runtime: python3.13
    Architectures: [arm64]
    MemorySize: 1024          # mais memória = mais CPU
    Timeout: 28               # abaixo do limite de 29 s do API Gateway
    Tracing: Active
    Environment:
      Variables:
        DB_SECRET_ARN: !Ref DbSecretArn

Parameters:
  DbSecretArn: { Type: String }
  PrivateSubnets: { Type: CommaDelimitedList }
  LambdaSg: { Type: String }

Resources:
  Api:
    Type: AWS::Serverless::HttpApi
    Properties:
      CorsConfiguration:
        AllowOrigins: ["https://app.empresa.com"]
        AllowMethods: ["*"]

  MonolitoFn:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: src/
      Handler: app.handler
      AutoPublishAlias: live
      DeploymentPreference:
        Type: Canary10Percent5Minutes      # 10% por 5 min, depois 100%
        Alarms: [!Ref ErrosAlarm]
      VpcConfig:                           # só se acessar RDS/ElastiCache
        SubnetIds: !Ref PrivateSubnets
        SecurityGroupIds: [!Ref LambdaSg]
      Policies:
        - AWSSecretsManagerGetSecretValuePolicy: { SecretArn: !Ref DbSecretArn }
      Events:
        Proxy:
          Type: HttpApi
          Properties: { ApiId: !Ref Api, Path: /{proxy+}, Method: ANY }

  ErrosAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      Namespace: AWS/Lambda
      MetricName: Errors
      Dimensions: [{ Name: FunctionName, Value: !Ref MonolitoFn }]
      Statistic: Sum
      Period: 60
      EvaluationPeriods: 1
      Threshold: 5
      ComparisonOperator: GreaterThanThreshold

Outputs:
  ApiUrl:
    Value: !Sub "https://${Api}.execute-api.${AWS::Region}.amazonaws.com"
```

### Passo 3 — Build e deploy

```bash
sam build
sam deploy --guided            # primeira vez: cria samconfig.toml
# próximas vezes:
sam deploy --no-confirm-changeset
```

O que acontece num deploy:

```mermaid
flowchart LR
    A[sam build] --> B[Empacota código<br/>+ dependências]
    B --> C[Upload no S3]
    C --> D[CloudFormation<br/>change set]
    D --> E[Publica nova versão<br/>da função: v13]
    E --> F[CodeDeploy move alias 'live'<br/>10% → v13 por 5 min]
    F --> G{Alarme disparou?}
    G -->|não| H[100% → v13 ✅]
    G -->|sim| I[alias volta para v12 ↩️]
```

### Passo 4 — Domínio customizado

```bash
aws apigatewayv2 create-domain-name --domain-name api.empresa.com \
  --domain-name-configurations CertificateArn=<acm-arn>,EndpointType=REGIONAL
aws apigatewayv2 create-api-mapping --domain-name api.empresa.com --api-id <api-id> --stage '$default'
# Route 53: registro A (alias) apontando para o domínio regional do API Gateway
```

### Passo 5 — Reduzir cold start

| Técnica | Efeito |
|---|---|
| Runtime leve (Node, Python, Go) ou **SnapStart** (Java, Python, .NET) | Cold start de segundos → centenas de ms |
| Inicializar clientes (DB, SDK) **fora** do handler | Reaproveitados entre invocações |
| Reduzir dependências / *tree shaking* | Pacote menor carrega mais rápido |
| **Provisioned Concurrency** | Ambientes pré-aquecidos (custo fixo) |
| Mais memória (`MemorySize`) | Mais CPU na inicialização |

### Passo 6 — Pipeline

```yaml
# GitHub Actions (trecho)
- uses: aws-actions/setup-sam@v2
- uses: aws-actions/configure-aws-credentials@v4
  with: { role-to-assume: arn:aws:iam::123456789012:role/gha-deploy, aws-region: sa-east-1 }
- run: sam build --use-container
- run: sam deploy --no-confirm-changeset --no-fail-on-empty-changeset --stack-name monolito-prod
```

> Migrações de banco: rode em uma **função separada** invocada pelo pipeline antes do `sam deploy`, ou num *custom resource*.

---

## 3. Estratégias de atualização

| Estratégia | No Lambda | Comentário |
|---|---|---|
| **All at once** | Alias aponta para a nova versão imediatamente | Simples, sem proteção |
| **Canary** | `Canary10Percent5Minutes`, `Canary10Percent30Minutes`… | Recomendado em produção |
| **Linear** | `Linear10PercentEvery1Minute`… | Mais gradual |
| **Rollback** | Alias volta para a versão anterior (segundos) | Automático por alarme |

## 4. Observabilidade

- **Logs:** CloudWatch Logs automaticamente (use logs estruturados em JSON; *Powertools for AWS Lambda* ajuda).
- **Métricas-chave:** `Duration` p95/p99, `Errors`, `Throttles`, `ConcurrentExecutions`, `InitDuration` (cold start).
- **Tracing:** X-Ray (`Tracing: Active`).
- **Alarmes:** erros > 1%, *throttles* > 0, duração próxima do timeout.

## 5. Checklist de produção

- [ ] `Timeout` < 29 s (API Gateway) e operações longas movidas para filas
- [ ] Conexões ao banco via RDS Proxy (ou DynamoDB)
- [ ] Concorrência reservada para proteger o banco e outras funções
- [ ] Alias + deploy canário com alarme de rollback
- [ ] Segredos no Secrets Manager/Parameter Store (com cache — Powertools/Lambda Extension)
- [ ] Throttling e WAF no API Gateway
- [ ] Uploads grandes direto ao S3 (URL pré-assinada)
- [ ] VPC só se necessário; com VPC, use VPC endpoints em vez de NAT quando possível

## 6. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Primeira requisição lenta | Cold start | SnapStart, menos dependências, Provisioned Concurrency |
| `503 / 504` do API Gateway | Função passou de 29 s | Assíncrono (SQS) + polling/webhook |
| `Too many connections` no banco | Muitos ambientes concorrentes | RDS Proxy, concorrência reservada |
| `429 TooManyRequestsException` | Cota de concorrência atingida | Pedir aumento de cota, reduzir duração |
| Pacote grande demais (> 250 MB descompactado) | Dependências pesadas | Imagem de container (até 10 GB) ou *layers* |

---

⬅️ [Voltar ao Monolito](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
