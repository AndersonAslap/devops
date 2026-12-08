# λ Microsserviços Serverless

> Cada microsserviço é um **stack independente** (SAM/CDK/Serverless Framework) contendo **suas funções Lambda, sua tabela DynamoDB, suas filas e suas permissões**. Um **API Gateway** expõe as rotas de cada serviço; a integração entre serviços acontece **por eventos** em um **barramento EventBridge** de domínio; fluxos que atravessam serviços (checkout) são **sagas** no **Step Functions**. Não há servidor, cluster nem custo ocioso — e o custo marginal de um serviço novo é praticamente **zero**.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura de microsserviços serverless](arquitetura.svg)

---

## 1. Como funciona

### Anatomia de um serviço serverless

```mermaid
flowchart TB
    subgraph orders["Stack: orders (repositório/pasta própria)"]
        R1["Lambda POST /orders"] --> T[(DynamoDB orders)]
        R2["Lambda GET /orders/{id}"] --> T
        T -->|DynamoDB Streams| PUB["Lambda/Pipe publicador"]
        Q[[SQS orders-in]] --> C1["Lambda consumidor<br/>PaymentApproved"]
        C1 --> T
    end
    PUB -->|OrderCreated| BUS{{EventBridge: dominio}}
    BUS -->|regra do payments| QP[[SQS payments-in]]
    BUS -->|regra do orders| Q
```

| Regra | Por quê |
|---|---|
| **Um stack por serviço** | Deploy, rollback e permissões independentes |
| **Dados privados** | Nenhum outro serviço lê a tabela `orders` diretamente |
| **Contrato = API + eventos** | Esquemas publicados no **EventBridge Schema Registry** |
| **Consumidores com fila própria** | *Buffer*, retry, DLQ e controle de concorrência por consumidor |

### Formas de expor as rotas

| Opção | Como | Quando |
|---|---|---|
| **Um API Gateway compartilhado** | Cada stack adiciona suas rotas (`/orders/*`) | Simples; exige coordenação de rotas |
| **Um API por serviço + domínio customizado** | *API mappings*: `api.empresa.com/orders` → API do orders | **Recomendado**: total independência |
| **Function URL por serviço** | URL HTTPS direta da função | Serviços internos/webhooks |

```mermaid
flowchart LR
    D[api.empresa.com] -->|/users| A1[HTTP API users]
    D -->|/orders| A2[HTTP API orders]
    D -->|/payments| A3[HTTP API payments]
```

### Saga de checkout (orquestrada)

```mermaid
stateDiagram-v2
    [*] --> CriarPedido
    CriarPedido --> ReservarEstoque
    ReservarEstoque --> Cobrar: ok
    ReservarEstoque --> CancelarPedido: sem estoque
    Cobrar --> ConfirmarPedido: aprovado
    Cobrar --> LiberarEstoque: recusado
    LiberarEstoque --> CancelarPedido
    ConfirmarPedido --> [*]
    CancelarPedido --> [*]
```

Cada etapa chama **a API ou um evento do serviço dono** — a máquina de estados não toca nos bancos dos outros serviços.

---

## 2. Como fazer — passo a passo

### Passo 1 — Barramento de eventos compartilhado (stack de plataforma)

```yaml
# platform/template.yaml
Resources:
  DominioBus:
    Type: AWS::Events::EventBus
    Properties: { Name: dominio }
  Arquivo:
    Type: AWS::Events::Archive              # permite "replay" de eventos
    Properties:
      SourceArn: !GetAtt DominioBus.Arn
      RetentionDays: 30
Outputs:
  BusArn:
    Value: !GetAtt DominioBus.Arn
    Export: { Name: dominio-bus-arn }
```

### Passo 2 — Stack de um serviço (orders)

```yaml
# services/orders/template.yaml
Transform: AWS::Serverless-2016-10-31
Globals:
  Function: { Runtime: python3.13, Architectures: [arm64], Tracing: Active, MemorySize: 512 }

Resources:
  OrdersApi:
    Type: AWS::Serverless::HttpApi
    Properties:
      Auth:
        DefaultAuthorizer: Jwt
        Authorizers:
          Jwt:
            IdentitySource: $request.header.Authorization
            JwtConfiguration:
              issuer: https://cognito-idp.sa-east-1.amazonaws.com/sa-east-1_XXXX
              audience: [app-client-id]

  Tabela:
    Type: AWS::DynamoDB::Table
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions: [{ AttributeName: pk, AttributeType: S }]
      KeySchema: [{ AttributeName: pk, KeyType: HASH }]
      StreamSpecification: { StreamViewType: NEW_IMAGE }

  CriarPedidoFn:
    Type: AWS::Serverless::Function
    Properties:
      Handler: criar.handler
      CodeUri: src/
      AutoPublishAlias: live
      DeploymentPreference: { Type: Canary10Percent5Minutes }
      Environment: { Variables: { TABLE: !Ref Tabela } }
      Policies: [{ DynamoDBCrudPolicy: { TableName: !Ref Tabela } }]
      Events:
        Api: { Type: HttpApi, Properties: { ApiId: !Ref OrdersApi, Path: /orders, Method: POST } }

  # Publica eventos a partir do Stream (outbox "natural" do DynamoDB) via EventBridge Pipes
  PublicadorPipe:
    Type: AWS::Pipes::Pipe
    Properties:
      RoleArn: !GetAtt PipeRole.Arn
      Source: !GetAtt Tabela.StreamArn
      SourceParameters:
        DynamoDBStreamParameters: { StartingPosition: LATEST, BatchSize: 10 }
        FilterCriteria:
          Filters: [{ Pattern: '{"eventName":["INSERT"]}' }]
      Target: !ImportValue dominio-bus-arn
      TargetParameters:
        EventBridgeEventBusParameters: { Source: orders, DetailType: OrderCreated }
  # (PipeRole com permissão de ler o stream e events:PutEvents omitida)

  # Consome eventos de outros serviços pela SUA fila
  EntradaDLQ: { Type: AWS::SQS::Queue }
  Entrada:
    Type: AWS::SQS::Queue
    Properties:
      RedrivePolicy: { deadLetterTargetArn: !GetAtt EntradaDLQ.Arn, maxReceiveCount: 5 }
  RegraPagamentos:
    Type: AWS::Events::Rule
    Properties:
      EventBusName: dominio
      EventPattern: { source: [payments], detail-type: [PaymentApproved, PaymentDeclined] }
      Targets: [{ Id: fila, Arn: !GetAtt Entrada.Arn }]
  # (QueuePolicy permitindo events.amazonaws.com enviar para a fila omitida)
  ConsumidorFn:
    Type: AWS::Serverless::Function
    Properties:
      Handler: consumidor.handler
      CodeUri: src/
      Policies: [{ DynamoDBCrudPolicy: { TableName: !Ref Tabela } }]
      Events:
        Fila:
          Type: SQS
          Properties:
            Queue: !GetAtt Entrada.Arn
            FunctionResponseTypes: [ReportBatchItemFailures]
            ScalingConfig: { MaximumConcurrency: 10 }

  Mapping:
    Type: AWS::ApiGatewayV2::ApiMapping
    Properties:
      DomainName: api.empresa.com
      ApiId: !Ref OrdersApi
      Stage: $default
      ApiMappingKey: orders            # api.empresa.com/orders/...
```

### Passo 3 — Deploy independente

```bash
cd services/orders
sam build && sam deploy --stack-name orders-prod --no-confirm-changeset
```

```mermaid
flowchart LR
    subgraph Pipelines
        P1[pipeline users] --> S1[(stack users-prod)]
        P2[pipeline orders] --> S2[(stack orders-prod)]
        P3[pipeline payments] --> S3[(stack payments-prod)]
    end
    P0[pipeline plataforma] --> S0[(stack platform: bus,<br/>domínio, Cognito)]
    S0 -.exports.-> S1 & S2 & S3
```

> Evite *exports* do CloudFormation demais entre stacks de serviços: eles criam acoplamento de deploy. Prefira **parâmetros do SSM** para compartilhar ARNs.

### Passo 4 — Saga com Step Functions (stack do serviço "checkout" ou do orders)

```yaml
  CheckoutSaga:
    Type: AWS::Serverless::StateMachine
    Properties:
      Type: STANDARD
      DefinitionUri: statemachine/checkout.asl.json
      Policies:
        - LambdaInvokePolicy: { FunctionName: !Ref ReservarFn }
        - EventBridgePutEventsPolicy: { EventBusName: dominio }
      Events:
        PedidoCriado:
          Type: EventBridgeRule
          Properties:
            EventBusName: dominio
            Pattern: { source: [orders], detail-type: [OrderCreated] }
```

Para aguardar a resposta de outro serviço de forma assíncrona, use o padrão **`.waitForTaskToken`**: a saga publica o pedido com um *token* e só continua quando o serviço responde `SendTaskSuccess/Failure`.

### Passo 5 — Contratos de eventos

- Registre esquemas no **EventBridge Schema Registry** (ou JSON Schema no repositório de contratos).
- Versione no `detail-type` ou em um campo `version`; **nunca** remova campos sem nova versão.
- Testes de contrato no CI de produtores e consumidores.

---

## 3. Observabilidade

- **X-Ray / Application Signals**: rastreia API Gateway → Lambda → DynamoDB → EventBridge → SQS → Lambda.
- **Powertools**: logs estruturados com `correlation_id`, métricas por serviço.
- **Por serviço**: dashboard RED, alarmes de DLQ, erros e *throttles*.
- **Barramento**: métricas `FailedInvocations` das regras; *archive* para *replay*.

## 4. Checklist de produção

- [ ] Um stack, um pipeline e um dono por serviço
- [ ] Nenhum acesso cruzado a tabelas (IAM garante)
- [ ] Fila + DLQ por consumidor de eventos; idempotência
- [ ] Concorrência reservada/máxima por função crítica
- [ ] Esquemas de eventos versionados
- [ ] Domínio customizado com *API mappings* por serviço
- [ ] Contas AWS separadas por ambiente (e, em escala, por domínio)

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Deploy de um serviço bloqueado por outro | *Exports* do CloudFormation em uso | SSM Parameters em vez de exports |
| Evento "sumiu" | Regra sem alvo válido / sem DLQ | DLQ no alvo da regra; métricas `FailedInvocations` |
| Ciclos de eventos infinitos | Serviço reage ao próprio evento | Filtrar `source`; eventos de domínio distintos |
| Latência alta em cadeia síncrona | Lambda chamando Lambda via HTTP | Preferir eventos; agregar dados (CQRS) |
| Explosão de funções e permissões | Granularidade fina demais | Uma função por *bounded context* ou por grupo de rotas |

---

⬅️ [Voltar aos Microsserviços](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
