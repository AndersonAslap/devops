# λ Sistema Distribuído Serverless

> O sistema é dividido em **funções Lambda com papéis distintos**, conectadas por **serviços gerenciados de integração**: a função da **API** responde rápido e coloca o trabalho no **SQS**; uma função **worker** consome a fila em lotes; o **EventBridge** dispara rotinas agendadas e reage a eventos; e o **Step Functions** orquestra fluxos longos com *retry* e compensação. Nada fica ligado esperando trabalho.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura distribuída serverless](arquitetura.svg)

---

## 1. Como funciona

### Peças e papéis

| Peça | Papel | Por que usar |
|---|---|---|
| **API Gateway + Lambda `api`** | Endpoint síncrono | Valida, grava, enfileira, responde `202` |
| **SQS + DLQ** | *Buffer* entre API e processamento | Absorve picos, retry automático |
| **Lambda `worker`** (event source mapping) | Processa mensagens em lotes | Escala com a fila, sem polling manual |
| **EventBridge Scheduler** | Cron gerenciado | Dispara Lambda/Step Functions/SQS em horário |
| **EventBridge (bus)** | Roteia eventos por regra | Desacopla produtores e consumidores |
| **Step Functions** | Orquestra etapas | Fluxos de minutos a 1 ano, retry, *catch*, paralelismo |
| **DynamoDB** | Estado | Sem conexões; escala junto |
| **S3** | Arquivos | Eventos de upload disparam funções |

### Como o Lambda consome o SQS (event source mapping)

```mermaid
sequenceDiagram
    participant Q as SQS
    participant ESM as Event Source Mapping<br/>(poller gerenciado)
    participant L as Lambda worker
    participant D as DLQ
    ESM->>Q: ReceiveMessage (long polling)
    Q-->>ESM: até 10 mensagens (batch)
    ESM->>L: Invoke(batch)
    alt todas OK
        L-->>ESM: sucesso
        ESM->>Q: DeleteMessageBatch
    else algumas falharam
        L-->>ESM: batchItemFailures: [id3, id7]
        ESM->>Q: apaga as OK, id3 e id7 voltam após o visibility timeout
    end
    Note over Q,D: após maxReceiveCount → DLQ
    Note over ESM: escala o nº de pollers/invocações<br/>conforme a fila cresce (respeitando MaximumConcurrency)
```

### Coreografia × Orquestração

```mermaid
flowchart TB
    subgraph Coreo["Coreografia (EventBridge)"]
        direction LR
        P1[Pedido criado] --> EB{{Event bus}}
        EB --> F1[Lambda estoque]
        EB --> F2[Lambda e-mail]
        EB --> F3[Lambda analytics]
    end
    subgraph Orq["Orquestração (Step Functions)"]
        direction LR
        S1[Reservar estoque] --> S2[Cobrar cartão]
        S2 -->|falhou| C1[Liberar estoque]
        S2 -->|ok| S3[Emitir nota]
    end
```

| | Coreografia | Orquestração |
|---|---|---|
| Quando | Reações independentes a um fato | Sequência com dependências e compensação |
| Visibilidade do fluxo | Espalhada | Centralizada (console mostra cada execução) |
| Acoplamento | Baixo | Orquestrador conhece as etapas |

---

## 2. Como fazer — passo a passo (AWS SAM)

### Passo 1 — Template

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31

Globals:
  Function:
    Runtime: nodejs22.x
    Architectures: [arm64]
    MemorySize: 512
    Tracing: Active
    Environment:
      Variables:
        TABLE: !Ref Tabela
        QUEUE_URL: !Ref Fila

Resources:
  Tabela:
    Type: AWS::DynamoDB::Table
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions: [{ AttributeName: pk, AttributeType: S }]
      KeySchema: [{ AttributeName: pk, KeyType: HASH }]

  DLQ:
    Type: AWS::SQS::Queue
    Properties: { MessageRetentionPeriod: 1209600 }

  Fila:
    Type: AWS::SQS::Queue
    Properties:
      VisibilityTimeout: 180               # ≥ 6 × timeout do worker
      RedrivePolicy: { deadLetterTargetArn: !GetAtt DLQ.Arn, maxReceiveCount: 5 }

  ApiFn:
    Type: AWS::Serverless::Function
    Properties:
      Handler: api.handler
      CodeUri: src/
      Timeout: 10
      Policies:
        - DynamoDBCrudPolicy: { TableName: !Ref Tabela }
        - SQSSendMessagePolicy: { QueueName: !GetAtt Fila.QueueName }
      Events:
        Post: { Type: HttpApi, Properties: { Path: /relatorios, Method: POST } }
        Get:  { Type: HttpApi, Properties: { Path: /relatorios/{id}, Method: GET } }

  WorkerFn:
    Type: AWS::Serverless::Function
    Properties:
      Handler: worker.handler
      CodeUri: src/
      Timeout: 30
      ReservedConcurrentExecutions: 20     # protege dependências
      Policies:
        - DynamoDBCrudPolicy: { TableName: !Ref Tabela }
        - S3WritePolicy: { BucketName: !Ref Saida }
      Events:
        Jobs:
          Type: SQS
          Properties:
            Queue: !GetAtt Fila.Arn
            BatchSize: 10
            MaximumBatchingWindowInSeconds: 5
            FunctionResponseTypes: [ReportBatchItemFailures]
            ScalingConfig: { MaximumConcurrency: 20 }

  FechamentoFn:
    Type: AWS::Serverless::Function
    Properties:
      Handler: fechamento.handler
      CodeUri: src/
      Timeout: 900
      Events:
        Diario:
          Type: ScheduleV2
          Properties:
            ScheduleExpression: "cron(0 3 * * ? *)"
            ScheduleExpressionTimezone: America/Sao_Paulo

  Saida:
    Type: AWS::S3::Bucket
```

### Passo 2 — Código da API (responde rápido)

```js
// src/api.js
const { DynamoDBClient, PutItemCommand } = require("@aws-sdk/client-dynamodb");
const { SQSClient, SendMessageCommand } = require("@aws-sdk/client-sqs");
const { randomUUID } = require("crypto");
const ddb = new DynamoDBClient({});      // fora do handler: reaproveitado
const sqs = new SQSClient({});

exports.handler = async (event) => {
  const id = randomUUID();
  await ddb.send(new PutItemCommand({
    TableName: process.env.TABLE,
    Item: { pk: { S: id }, status: { S: "PENDENTE" } },
  }));
  await sqs.send(new SendMessageCommand({
    QueueUrl: process.env.QUEUE_URL,
    MessageBody: JSON.stringify({ id, versao: 1 }),
  }));
  return { statusCode: 202, body: JSON.stringify({ id }) };
};
```

### Passo 3 — Worker com falha parcial de lote

```js
// src/worker.js
exports.handler = async (event) => {
  const batchItemFailures = [];
  for (const record of event.Records) {
    try {
      const { id } = JSON.parse(record.body);
      await gerarRelatorio(id);          // idempotente: se já PRONTO, não refaz
    } catch (err) {
      console.error({ id: record.messageId, err: err.message });
      batchItemFailures.push({ itemIdentifier: record.messageId });
    }
  }
  return { batchItemFailures };          // só as falhas voltam para a fila
};
```

### Passo 4 — Fluxo longo com Step Functions

```yaml
  Checkout:
    Type: AWS::Serverless::StateMachine
    Properties:
      Type: STANDARD
      Definition:
        StartAt: ReservarEstoque
        States:
          ReservarEstoque:
            Type: Task
            Resource: arn:aws:states:::lambda:invoke
            Parameters: { FunctionName: !Ref ReservarFn, "Payload.$": "$" }
            Retry: [{ ErrorEquals: ["States.TaskFailed"], MaxAttempts: 3, BackoffRate: 2 }]
            Next: Cobrar
          Cobrar:
            Type: Task
            Resource: arn:aws:states:::lambda:invoke
            Parameters: { FunctionName: !Ref CobrarFn, "Payload.$": "$" }
            Catch: [{ ErrorEquals: ["States.ALL"], Next: LiberarEstoque }]
            Next: Sucesso
          LiberarEstoque:
            Type: Task
            Resource: arn:aws:states:::lambda:invoke
            Parameters: { FunctionName: !Ref LiberarFn, "Payload.$": "$" }
            Next: Falha
          Sucesso: { Type: Succeed }
          Falha: { Type: Fail }
```

### Passo 5 — Deploy

```bash
sam build && sam deploy --stack-name app-prod --capabilities CAPABILITY_IAM
```

Todo o sistema (funções, fila, tabela, agendas, máquinas de estado) é **um stack** CloudFormation versionado — rollback automático se o deploy falhar.

---

## 3. Limites importantes

| Limite | Valor | Implicação |
|---|---|---|
| Duração máxima da Lambda | 15 min | Trabalhos maiores → Step Functions (dividir) ou Fargate |
| Concorrência padrão da conta | 1.000 por região (ampliável) | Use `ReservedConcurrentExecutions`/`MaximumConcurrency` por função |
| Tamanho da mensagem SQS | 256 KB (até 1 MiB em configurações recentes) | Payloads grandes: guardar no S3 e enviar a referência |
| Step Functions Standard | Até 1 ano por execução | Ótimo para fluxos longos com espera humana |
| Step Functions Express | Até 5 min, alto volume, mais barato | Fluxos curtos e frequentes |

## 4. Observabilidade

- **Powertools for AWS Lambda**: logs estruturados, métricas (EMF) e tracing com uma linha.
- **X-Ray / CloudWatch Application Signals**: mapa de serviços API → SQS → worker.
- **Alarmes:** idade da mensagem mais antiga, DLQ > 0, `Throttles`, `Errors`, execuções falhas do Step Functions.

## 5. Checklist de produção

- [ ] `ReportBatchItemFailures` habilitado nos consumidores SQS
- [ ] Idempotência (Powertools Idempotency + DynamoDB)
- [ ] `MaximumConcurrency` / concorrência reservada para proteger dependências
- [ ] DLQ em filas **e** destinos de falha em invocações assíncronas (`OnFailure`)
- [ ] Payloads grandes no S3, mensagens só com referência
- [ ] Um stack por ambiente; deploy canário nas funções síncronas

## 6. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Lote inteiro reprocessado por 1 erro | Sem `ReportBatchItemFailures` | Habilitar e retornar `batchItemFailures` |
| Mensagens duplicadas | *At-least-once* | Idempotência |
| Throttling em outras funções | Worker consumiu toda a concorrência | `MaximumConcurrency` no event source |
| Job agendado excede 15 min | Trabalho grande demais | Dividir com Step Functions (*Map*) ou Fargate |

---

⬅️ [Voltar ao Distribuído](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
