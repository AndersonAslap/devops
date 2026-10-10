# 04 — Usando KEDA: ScaledObject, ScaledJob e TriggerAuthentication

Manifestos completos em [`exemplo/`](exemplo/README.md).

## Índice

1. [ScaledObject: anatomia](#1-scaledobject-anatomia)
2. [Campos explicados](#2-campos-explicados)
3. [Scalers mais usados](#3-scalers-mais-usados)
4. [TriggerAuthentication](#4-triggerauthentication)
5. [ScaledJob](#5-scaledjob)
6. [Controle fino: behavior, fallback, pausa](#6-controle-fino-behavior-fallback-pausa)
7. [Usando com o chart Helm do módulo 13](#7-usando-com-o-chart-helm-do-módulo-13)
8. [Como escolher o scaler e o alvo](#8-como-escolher-o-scaler-e-o-alvo)

---

# 1. ScaledObject: anatomia

```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata:
  name: worker-pedidos
  namespace: loja
spec:
  scaleTargetRef:                 # QUEM escalar
    apiVersion: apps/v1
    kind: Deployment
    name: worker-pedidos
  pollingInterval: 30             # de quanto em quanto tempo consultar (s)
  cooldownPeriod: 300             # quanto esperar sem atividade antes de ir a 0 (s)
  minReplicaCount: 0              # piso (0 = scale to zero)
  maxReplicaCount: 20             # teto
  triggers:                       # O QUE observar (um ou mais)
    - type: rabbitmq
      metadata:
        queueName: pedidos
        mode: QueueLength
        value: "20"               # alvo: 20 mensagens por réplica
        activationValue: "5"      # só ativa (0→1) com mais de 5 mensagens
      authenticationRef:
        name: rabbitmq-auth       # credenciais (TriggerAuthentication)
```

# 2. Campos explicados

| Campo | Padrão | Significado |
|-------|--------|-------------|
| `scaleTargetRef.name` | — | Workload a escalar (no mesmo namespace). `kind` padrão: `Deployment` |
| `pollingInterval` | 30 | Intervalo de consulta aos scalers. Menor = reage mais rápido, mais carga na fonte |
| `cooldownPeriod` | 300 | Tempo **sem atividade** antes de ir para `idleReplicaCount`/0. **Só afeta o 1 → 0** |
| `minReplicaCount` | 0 | Mínimo de réplicas. `≥ 1` desliga o scale to zero |
| `maxReplicaCount` | 100 | Teto. **Sempre defina explicitamente** |
| `idleReplicaCount` | — | Réplicas quando inativo (hoje só é suportado `0`) |
| `fallback` | — | Réplicas a usar se o scaler falhar `failureThreshold` vezes seguidas |
| `advanced.horizontalPodAutoscalerConfig.behavior` | — | Política de subida/descida do HPA (estabilização, velocidade) |
| `advanced.restoreToOriginalReplicaCount` | false | Ao apagar o ScaledObject, restaura as réplicas originais do Deployment |
| `advanced.scalingModifiers` | — | Fórmula combinando vários triggers |
| `triggers[].type` | — | Tipo do scaler (`rabbitmq`, `kafka`, `cron`…) |
| `triggers[].metadata` | — | Parâmetros do scaler (fila, tópico, query…) |
| `triggers[].metricType` | `AverageValue` | `AverageValue` \| `Value` \| `Utilization` |
| `triggers[].authenticationRef` | — | Referência a `TriggerAuthentication` |
| `triggers[].name` | — | Nome do trigger (útil em `scalingModifiers`) |

Regras importantes:

- **Um workload só pode ter um `ScaledObject`.** E **não pode** já ter um HPA próprio (o webhook recusa).
- Com **somente** `cpu`/`memory`, `minReplicaCount` deve ser `≥ 1`.
- `value` e `activationValue` são **strings** no YAML (`"20"`).

# 3. Scalers mais usados

Catálogo completo (~70): [keda.sh/docs/scalers](https://keda.sh/docs/latest/scalers/).

## 3.1 cron — escala por horário

```yaml
- type: cron
  metadata:
    timezone: America/Sao_Paulo
    start: "0 8 * * 1-5"          # liga às 08:00 de seg a sex
    end:   "0 19 * * 1-5"         # desliga às 19:00
    desiredReplicas: "5"
```

Fora da janela, a métrica fica inativa (o `ScaledObject` vai a `minReplicaCount`). Ótimo para **economizar em dev/hml** e para **pré-aquecer** antes de picos previsíveis.

## 3.2 cpu / memory — como o HPA nativo

```yaml
- type: cpu
  metricType: Utilization         # % do request de CPU
  metadata:
    value: "70"
- type: memory
  metricType: AverageValue
  metadata:
    value: "400Mi"
```

Requer `metrics-server` e `resources.requests` definidos nos pods. **Não permite scale to zero.** Útil como *complemento* de outro trigger.

## 3.3 rabbitmq — tamanho da fila

```yaml
- type: rabbitmq
  metadata:
    protocol: amqp                # ou http
    queueName: pedidos
    mode: QueueLength             # ou MessageRate
    value: "20"
    activationValue: "5"
  authenticationRef:
    name: rabbitmq-auth           # fornece o parâmetro "host" (URL com credenciais)
```

## 3.3b aws-sqs-queue

```yaml
- type: aws-sqs-queue
  metadata:
    queueURL: https://sqs.sa-east-1.amazonaws.com/123456789012/pedidos
    queueLength: "20"             # mensagens por réplica
    awsRegion: sa-east-1
    identityOwner: operator       # credencial vem do operator (IRSA) / podIdentity
  authenticationRef:
    name: aws-irsa
```

## 3.4 kafka — lag do consumer group

```yaml
- type: kafka
  metadata:
    bootstrapServers: kafka.kafka.svc:9092
    consumerGroup: pedidos-consumer
    topic: pedidos
    lagThreshold: "50"            # lag por réplica
    activationLagThreshold: "10"
    offsetResetPolicy: latest
```

⚠️ Réplicas **acima do número de partições** do tópico ficam ociosas (um consumer por partição). Por padrão o KEDA limita a escala ao nº de partições; ajuste `maxReplicaCount` coerentemente.

## 3.5 prometheus — qualquer métrica

```yaml
- type: prometheus
  metadata:
    serverAddress: http://prometheus.monitoring.svc:9090
    query: sum(rate(http_requests_total{app="api"}[2m]))
    threshold: "100"              # 100 req/s por réplica
    activationThreshold: "5"
```

É o scaler mais flexível: qualquer coisa que você meça vira gatilho (requisições/s, pedidos em andamento, duração de fila interna). A `query` deve devolver **um único valor**.

## 3.6 Outros populares

| Scaler | Gatilho |
|--------|---------|
| `redis` / `redis-streams` | Tamanho de lista / pendências de stream |
| `postgresql` / `mysql` / `mongodb` | Resultado de uma query (ex.: `SELECT count(*) WHERE status='pendente'`) |
| `azure-servicebus`, `gcp-pubsub`, `aws-kinesis-stream` | Filas/streams gerenciados |
| `metrics-api` | Qualquer endpoint HTTP que devolva JSON |
| `external` / `external-push` | Scaler customizado (gRPC) feito por você |
| **KEDA HTTP Add-on** | Requisições HTTP, scale to zero com *interceptor* |

# 4. TriggerAuthentication

Separa as **credenciais** do `ScaledObject`:

```yaml
apiVersion: v1
kind: Secret
metadata: { name: rabbitmq-secret, namespace: loja }
stringData:
  host: amqp://usuario:senha@rabbitmq.mensageria.svc:5672/   # NÃO commite; crie por fora
---
apiVersion: keda.sh/v1alpha1
kind: TriggerAuthentication
metadata: { name: rabbitmq-auth, namespace: loja }
spec:
  secretTargetRef:
    - parameter: host            # nome do parâmetro esperado pelo scaler
      name: rabbitmq-secret
      key: host
```

Fontes de credencial suportadas:

| Método | Exemplo | Quando |
|--------|---------|--------|
| `secretTargetRef` | Secret do Kubernetes | Simples; combine com External Secrets |
| `env` | Variáveis do container do workload alvo | Reutiliza o que a app já recebe |
| `podIdentity` | `provider: aws` (IRSA), `azure-workload`, `gcp` | **Preferido em nuvem**: sem segredo estático |
| `hashiCorpVault`, `azureKeyVault`, `awsSecretManager` | Cofre direto | Segredos centralizados |

`ClusterTriggerAuthentication` é a versão global (referenciada com `authenticationRef.kind: ClusterTriggerAuthentication`), útil para credenciais compartilhadas, mas dá acesso a **todos** os namespaces: use com parcimônia.

# 5. ScaledJob

Para tarefas finitas: um Job por unidade de trabalho.

```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledJob
metadata: { name: transcodifica-video, namespace: loja }
spec:
  jobTargetRef:
    parallelism: 1
    completions: 1
    backoffLimit: 2
    activeDeadlineSeconds: 3600
    template:
      spec:
        restartPolicy: Never
        containers:
          - name: worker
            image: minha-org/transcoder:1.4.0
  pollingInterval: 30
  maxReplicaCount: 10                  # no máximo 10 Jobs simultâneos
  successfulJobsHistoryLimit: 5
  failedJobsHistoryLimit: 5
  scalingStrategy:
    strategy: accurate                 # como calcular quantos Jobs criar (default | custom | accurate | eager)
  triggers:
    - type: rabbitmq
      metadata: { queueName: videos, mode: QueueLength, value: "1" }   # 1 Job por mensagem
      authenticationRef: { name: rabbitmq-auth }
```

Cuidado: o Job deve **consumir uma mensagem e terminar**; se ele não consumir/ackar a mensagem, o KEDA continua vendo a fila cheia e cria Jobs sem parar (até `maxReplicaCount`).

# 6. Controle fino: behavior, fallback, pausa

```yaml
spec:
  fallback:                        # se a fonte cair, não deixe o workload a 0
    failureThreshold: 3
    replicas: 4
  advanced:
    restoreToOriginalReplicaCount: false
    horizontalPodAutoscalerConfig:
      behavior:                    # mesmo schema do HPA
        scaleUp:
          stabilizationWindowSeconds: 0
          policies:
            - { type: Percent, value: 100, periodSeconds: 30 }   # dobra a cada 30s
        scaleDown:
          stabilizationWindowSeconds: 300   # espera 5 min antes de reduzir
          policies:
            - { type: Pods, value: 2, periodSeconds: 60 }       # remove até 2 pods/min
```

- **`fallback`**: só vale para triggers com `metricType: AverageValue` (não `cpu`/`memory`). Sem ele, uma falha da fonte pode deixar o HPA sem métrica.
- **`behavior`**: sobe rápido, desce devagar evita "serrote" (flapping).
- **Pausar o autoscaling** (manutenção, incidente) sem apagar o objeto:

```bash
kubectl annotate scaledobject worker-pedidos autoscaling.keda.sh/paused="true"           # congela no nº atual
kubectl annotate scaledobject worker-pedidos autoscaling.keda.sh/paused-replicas="3"     # congela em 3
kubectl annotate scaledobject worker-pedidos autoscaling.keda.sh/paused-                 # retoma
```

# 7. Usando com o chart Helm do módulo 13

O chart `web-app` tem `keda.enabled`. O Helm gera o `ScaledObject` a partir dos values e **omite `spec.replicas`** do Deployment (para o Helm e o KEDA não brigarem):

```yaml
# values (exemplo)
autoscaling:
  enabled: false                   # HPA nativo desligado: não use os dois
keda:
  enabled: true
  minReplicaCount: 2
  maxReplicaCount: 10
  triggers:
    - type: cpu
      metricType: Utilization
      metadata: { value: "70" }
```

```bash
helm upgrade --install web-app ../13-helm-charts/exemplo/web-app -n hml \
  -f ../13-helm-charts/exemplo/envs/values-hml.yaml \
  -f ../13-helm-charts/exemplo/envs/values-keda-cron.yaml
kubectl -n hml get scaledobject,hpa
```

Para filas, o `TriggerAuthentication` (e o Secret) é criado fora do chart do app (ou como outro template/chart), e o trigger referencia `authenticationRef.name`.

# 8. Como escolher o scaler e o alvo

```mermaid
flowchart TD
    A["O que dispara a necessidade de mais pods?"] --> B{"Trabalho acumulado<br/>numa fila/stream?"}
    B -- "Sim" --> C["Scaler da fila/Kafka<br/>alvo = msgs ou lag por réplica"]
    B -- "Não" --> D{"Horário previsível?"}
    D -- "Sim" --> E["cron (piso/janela)"]
    D -- "Não" --> F{"Métrica de negócio/app<br/>já no Prometheus?"}
    F -- "Sim" --> G["prometheus"]
    F -- "Não" --> H{"CPU/memória<br/>representa a carga?"}
    H -- "Sim" --> I["HPA nativo ou KEDA cpu/memory"]
    H -- "Não" --> J["Scaler de query (SQL), metrics-api ou external"]
```

**Como definir o alvo por réplica (`value`)**: meça quantas mensagens/s **uma** réplica processa (throughput) e quanto atraso é aceitável.

```text
alvo = throughput_por_réplica (msg/s) × atraso_máximo_aceito (s)
Ex.: 5 msg/s × 40 s = 200 mensagens por réplica → value: "200"
```

Alvo muito baixo = muitas réplicas e custo; muito alto = fila alta e demora.

Próximo: [05 — Boas práticas](05-boas-praticas.md)
