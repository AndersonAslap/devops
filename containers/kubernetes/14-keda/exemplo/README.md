# Exemplos de KEDA

| Arquivo | O que demonstra | Dependências |
|---------|-----------------|--------------|
| `00-namespace.yaml` | Namespace `keda-demo` | — |
| `01-app-deployment.yaml` | Deployment alvo (sem `replicas`, de propósito) | — |
| `02-scaledobject-cron-demo.yaml` | **Scale to zero** (0 ⇄ 3) alternando a cada minuto | **Só o KEDA** |
| `03-scaledobject-cpu-memory.yaml` | Equivalente ao HPA nativo, com `behavior` | KEDA + metrics-server |
| `04-rabbitmq-worker.yaml` | Worker de fila: `TriggerAuthentication` + `ScaledObject` + `fallback` | RabbitMQ e imagem de consumidor |
| `05-scaledobject-prometheus.yaml` | Escala por req/s (query PromQL) | Prometheus |
| `06-scaledjob-fila.yaml` | Um Job por mensagem (`ScaledJob`) | RabbitMQ e imagem do job |
| `07-scaledobject-producao-modelo.yaml` | **Modelo de produção**: cron (piso) + fila (picos), fallback, behavior | Adapte |
| `keda-values-prod.yaml` | Values do chart do **próprio KEDA** para produção | — |

> Os arquivos `04`, `05`, `06` e `07` são **modelos**: apontam para serviços/imagens fictícios (`minha-org/...`, `rabbitmq.mensageria`). Ajuste antes de aplicar. Só os `00-03` rodam como estão.
> Um Deployment aceita **um único** `ScaledObject`: aplique o `02` **ou** o `03` **ou** o `05` por vez no `demo-app`.

## Demo passo a passo (scale to zero, sem dependências)

```bash
# 1. Instale o KEDA (veja ../03-instalacao.md)
helm repo add kedacore https://kedacore.github.io/charts && helm repo update
helm install keda kedacore/keda -n keda --create-namespace --wait
kubectl -n keda get pods

# 2. Aplique a aplicação e o ScaledObject de cron
kubectl apply -f 00-namespace.yaml -f 01-app-deployment.yaml
kubectl apply -f 02-scaledobject-cron-demo.yaml

# 3. Observe (em outro terminal): réplicas alternando entre 0 e 3
kubectl -n keda-demo get deploy demo-app -w
kubectl -n keda-demo get scaledobject,hpa
```

O que observar:

```text
Minuto par   -> trigger cron ATIVO   -> ScaledObject ACTIVE=True  -> KEDA escala 0->1, HPA leva a 3
Minuto ímpar -> trigger INATIVO      -> após cooldownPeriod(30s) -> KEDA escala para 0
```

```bash
kubectl -n keda-demo describe scaledobject demo-app-cron     # Conditions e Events
kubectl get hpa -n keda-demo                                  # HPA "keda-hpa-demo-app-cron" criado pelo KEDA
kubectl -n keda logs deploy/keda-operator --tail=30
```

Experimentos:

```bash
# Pausar o autoscaling congelando em 2 réplicas
kubectl -n keda-demo annotate scaledobject demo-app-cron autoscaling.keda.sh/paused-replicas="2"
kubectl -n keda-demo annotate scaledobject demo-app-cron autoscaling.keda.sh/paused-replicas-   # retomar

# Tentar criar um HPA manual para o mesmo Deployment: o webhook do KEDA recusa
kubectl -n keda-demo autoscale deploy demo-app --min=1 --max=3
```

Limpeza:

```bash
kubectl delete namespace keda-demo
helm uninstall keda -n keda       # CRDs permanecem: veja ../03-instalacao.md#6-remoção
```
