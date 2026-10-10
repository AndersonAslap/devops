# Módulo 14 — KEDA (Kubernetes Event-driven Autoscaling)

Documentação do KEDA: o que é, como funciona por dentro, como instalar e usar com Kubernetes e boas práticas para produção, com manifestos de exemplo.

## Ordem de leitura

| #  | Arquivo | Conteúdo |
|----|---------|----------|
| 01 | [01-o-que-e-keda.md](01-o-que-e-keda.md) | O problema do HPA, o que é o KEDA, quando usar, comparação com HPA/VPA/Cluster Autoscaler |
| 02 | [02-arquitetura-e-funcionamento.md](02-arquitetura-e-funcionamento.md) | Componentes, como escala de 0→1→N, CRDs, algoritmo, diagramas |
| 03 | [03-instalacao.md](03-instalacao.md) | Instalar com Helm, verificar, configurar para produção, atualizar, remover |
| 04 | [04-usando-scaledobject-scaledjob.md](04-usando-scaledobject-scaledjob.md) | `ScaledObject`, `ScaledJob`, `TriggerAuthentication`, scalers mais usados (cron, cpu, RabbitMQ, Kafka, SQS, Prometheus…) |
| 05 | [05-boas-praticas.md](05-boas-praticas.md) | Dimensionamento, resiliência, segurança, observabilidade, GitOps, anti-padrões, troubleshooting |
| —  | [exemplo/](exemplo/README.md) | Manifestos prontos e um demo que roda sem dependências externas |

## Em uma imagem

```mermaid
flowchart LR
    subgraph FONTES["Fontes de eventos"]
        Q["Filas<br/>RabbitMQ, SQS, Kafka"]
        M["Métricas<br/>Prometheus"]
        T["Tempo<br/>Cron"]
        O["Outros<br/>~70 scalers"]
    end
    KEDA["KEDA<br/>(operator + metrics adapter)"]
    HPA["HPA<br/>(criado e gerenciado pelo KEDA)"]
    WL["Deployment / StatefulSet / Job<br/>0 ⇄ 1 ⇄ N réplicas"]

    FONTES -- "KEDA consulta" --> KEDA
    KEDA -- "0⇄1: o próprio KEDA" --> WL
    KEDA -- "métricas externas" --> HPA
    HPA -- "1⇄N" --> WL
```

## Conexão com o módulo 13 (Helm)

O chart [`13-helm-charts/exemplo/web-app`](../13-helm-charts/exemplo/web-app) já traz o template opcional `keda-scaledobject.yaml` (`keda.enabled`). O [exemplo do módulo 13](../13-helm-charts/exemplo/README.md#47-keda-opcional-depois-do-módulo-14) mostra como trocar o HPA por um `ScaledObject` apenas com values.

## Pré-requisitos

- Um cluster Kubernetes (kind/minikube servem) e `kubectl`.
- Helm 3 (módulo 13).
- Conhecer Deployment e Service ([módulo 01](../01-primeiros-passos/resumo.md)) e o conceito de HPA (explicado no [01](01-o-que-e-keda.md)).
