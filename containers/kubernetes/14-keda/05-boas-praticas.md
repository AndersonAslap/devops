# 05 — Boas práticas com KEDA

## Índice

1. [Dimensionamento e parâmetros](#1-dimensionamento-e-parâmetros)
2. [Preparar a aplicação para escalar](#2-preparar-a-aplicação-para-escalar)
3. [Resiliência do próprio KEDA](#3-resiliência-do-próprio-keda)
4. [Segurança](#4-segurança)
5. [Observabilidade](#5-observabilidade)
6. [GitOps e Helm](#6-gitops-e-helm)
7. [Anti-padrões](#7-anti-padrões)
8. [Troubleshooting](#8-troubleshooting)
9. [Checklist de produção](#9-checklist-de-produção)

---

# 1. Dimensionamento e parâmetros

| Parâmetro | Recomendação |
|-----------|--------------|
| `maxReplicaCount` | **Sempre explícito.** O padrão (100) pode derrubar o banco/API downstream ou estourar a quota/custo. Dimensione pelo que a **dependência** suporta, não só pelo cluster |
| `minReplicaCount` | `0` para jobs assíncronos tolerantes a *cold start*; `≥ 1` (ou `≥ 2` em prod) para o que tem SLA de latência |
| `pollingInterval` | 15-30 s costuma bastar. Valores baixos aumentam carga na fonte (e custo de API em SQS/CloudWatch). Cuidado: menor que ~10 s raramente compensa |
| `cooldownPeriod` | Maior que o tempo típico entre rajadas, para evitar "liga/desliga" (cold starts em série). Padrão 300 s é bom ponto de partida |
| Alvo (`value`) | Calcule a partir do **throughput medido** de uma réplica, não por chute ([04, seção 8](04-usando-scaledobject-scaledjob.md#8-como-escolher-o-scaler-e-o-alvo)) |
| `activationValue` | Use para evitar acordar com 1 item quando o cold start é caro |
| `behavior` | Suba rápido, desça devagar (`scaleDown.stabilizationWindowSeconds` 300+) |
| `fallback` | Defina para triggers críticos: se a fonte cair, mantém N réplicas em vez de ficar às cegas |

**Combine triggers** para robustez: um trigger `cron` como "piso" em horário de pico + trigger de fila para os picos. O maior resultado vence.

```mermaid
flowchart LR
    subgraph T["Triggers do ScaledObject"]
        C["cron: piso 5 pods<br/>(08h-19h)"]
        Q["fila: ceil(msgs/20)"]
    end
    C & Q --> MAX["máximo entre eles"] --> LIM["limites min/max"] --> D["Deployment"]
```

# 2. Preparar a aplicação para escalar

O KEDA decide **quando** criar e remover pods; a aplicação precisa **suportar** isso:

- **Graceful shutdown**: trate `SIGTERM`, termine a mensagem em andamento e **só então** confirme (ack) e saia. Ajuste `terminationGracePeriodSeconds` ao tempo máximo de processamento. Sem isso, o scale down mata trabalho no meio.
- **Consumidores idempotentes**: com *at-least-once delivery*, a mesma mensagem pode chegar duas vezes (ex.: pod morto antes do ack). Processar duas vezes não pode causar dano.
- **Prefetch/concorrência controlados**: um worker que puxa 1000 mensagens de uma vez impede que as outras réplicas ajudem. Use *prefetch* baixo (RabbitMQ) ou `max.poll.records` adequado (Kafka).
- **Tarefas longas** (minutos/horas): prefira **`ScaledJob`**; um `ScaledObject` pode escolher matar o pod que está processando.
- **Cold start rápido**: imagem pequena, probes sensatas, pré-baixar imagem em nós quentes ([dúvida 001](../duvidas/001-onde-as-imagens-ficam-salvas.md): cache no Node). O tempo de partida é a latência do scale from zero.
- **Readiness probe** correta, para não receber tráfego (em casos HTTP) antes de estar pronto.
- **`requests` de CPU/memória definidos**, indispensável para `cpu/memory` `Utilization` e para o scheduler.
- **PodDisruptionBudget** quando tem `minReplicaCount ≥ 2` e serviço crítico.

# 3. Resiliência do próprio KEDA

- **Operator com 2 réplicas** (ativo/standby via leader election) e PDB.
- **Recursos e prioridade**: `requests` definidos e `priorityClassName` alto; rode em nós estáveis (não spot).
- **Autoscaler de nós** (Karpenter / Cluster Autoscaler): sem ele, o KEDA cria pods que ficam `Pending`.
- **Quotas de namespace** coerentes com `maxReplicaCount` (`ResourceQuota` que impeça o ScaledObject de passar do budget).
- **Se o KEDA cair**: o HPA e os pods existentes continuam; o que para é a ativação 0 ⇄ 1 e a atualização das métricas externas. Defina `fallback` e monitore.
- Teste de caos: derrube o operator em hml e confirme o comportamento.

# 4. Segurança

- **Mínimo privilégio nas credenciais dos scalers**: o usuário da fila só precisa de permissão de **leitura de métricas/tamanho**, não de consumir/publicar.
- Prefira **identidade de workload** (IRSA, Azure Workload Identity, GKE Workload Identity) a segredos estáticos.
- Prefira **`TriggerAuthentication`** (namespaced) a `ClusterTriggerAuthentication`. A global dá a qualquer namespace a possibilidade de usar a credencial.
- **Quem pode criar `ScaledObject`/`TriggerAuthentication` decide o que o KEDA consulta e com qual credencial.** Restrinja por RBAC e use admission (Kyverno/OPA) para limitar `maxReplicaCount`, tipos de scaler e hosts permitidos.
- Segredos fora do Git (External Secrets, Sealed Secrets), nunca no `ScaledObject`.
- Mantenha o KEDA **atualizado** (patches de segurança) e restrinja o acesso de rede do operator às fontes necessárias (NetworkPolicy).

# 5. Observabilidade

O KEDA expõe métricas Prometheus (operator e metrics-apiserver). As mais úteis (nomes podem variar conforme a versão):

| Métrica | Uso |
|---------|-----|
| `keda_scaler_active` | Se o scaler está ativo (workload deve rodar) |
| `keda_scaler_metrics_value` | Valor lido da fonte (ex.: tamanho da fila) |
| `keda_scaler_errors_total` / `keda_scaled_object_errors_total` | **Alerte**: erros de leitura (credenciais, rede, query inválida) |
| `keda_scaler_metrics_latency_seconds` | Latência de leitura da fonte |
| `keda_internal_scale_loop_latency` | Atraso no loop do KEDA |

Alertas recomendados:
- erros de scaler > 0 por N minutos;
- `ScaledObject` com condição `Ready=False`;
- HPA no `maxReplicas` por muito tempo (talvez o teto esteja baixo ou a fonte esteja saturada);
- fila/lag crescendo **apesar** de réplicas no máximo;
- pods `Pending` (falta capacidade de nós).

Comandos de rotina:

```bash
kubectl get scaledobject -A                         # READY / ACTIVE / FALLBACK / PAUSED
kubectl describe scaledobject <nome> -n <ns>        # Conditions e Events
kubectl get hpa -n <ns>                             # keda-hpa-<nome>: TARGETS e REPLICAS
kubectl -n keda logs deploy/keda-operator --tail=100
```

Dashboards: o repositório do KEDA publica um dashboard Grafana de referência. Cruze **métrica da fonte × réplicas × tempo de processamento**.

# 6. GitOps e Helm

- **Instale o KEDA antes** das aplicações (sync wave no Argo / `dependsOn` no Flux): o CRD precisa existir.
- **Não declare `spec.replicas`** no Deployment gerenciado pelo KEDA (o chart do módulo 13 já omite). Se o Argo reclamar de drift: `ignoreDifferences` em `/spec/replicas`.
- **Um dono do autoscaling**: ou HPA nativo, ou KEDA, nunca os dois no mesmo Deployment (o KEDA já cria um HPA).
- Versione `ScaledObject` junto do app (mesmo chart/repo), com **values por ambiente** (dev: `minReplicaCount: 0` e cron; prod: `minReplicaCount: 2`).
- Use **`restoreToOriginalReplicaCount`** com cuidado: ao migrar de HPA para KEDA, saiba qual contagem de réplicas é restaurada.

# 7. Anti-padrões

| Anti-padrão | Problema | Faça assim |
|-------------|----------|------------|
| `maxReplicaCount` padrão (100) | Estoura banco/API/quota/custo | Defina o teto pela dependência |
| Scale to zero em serviço com SLA de latência | Cold start em toda requisição | `minReplicaCount ≥ 1` |
| `ScaledObject` + HPA manual no mesmo Deployment | Conflito (webhook recusa) | Só o KEDA |
| Escalar só por `cpu/memory` com `minReplicaCount: 0` | Impossível (não há métrica sem pods) | Trigger de evento, ou `min ≥ 1` |
| Alvo `value` por chute | Superdimensionado ou fila crescendo | Medir throughput da réplica |
| Worker sem tratamento de `SIGTERM` | Mensagens perdidas/duplicadas no scale down | Graceful shutdown + idempotência |
| Credenciais de admin da fila no TriggerAuthentication | Excesso de privilégio | Usuário só-leitura de métricas |
| `ClusterTriggerAuthentication` para tudo | Vazamento de acesso entre namespaces | `TriggerAuthentication` por namespace |
| Mais réplicas que partições Kafka | Consumidores ociosos pagos à toa | `maxReplicaCount ≤ partições` |
| Jobs longos num `ScaledObject` | Pod com tarefa em andamento pode ser removido | `ScaledJob` |
| `pollingInterval` muito baixo contra API paga | Custo/rate limit | 30 s ou mais; avalie `useCachedMetrics` |
| Sem autoscaler de nós | Pods `Pending` | Karpenter/Cluster Autoscaler |

# 8. Troubleshooting

```mermaid
flowchart TD
    S["Não escala como esperado"] --> A{"kubectl get scaledobject<br/>READY = True?"}
    A -- "Não" --> A1["describe: erro de trigger<br/>(credencial, host, query, nome da fila)<br/>+ logs do keda-operator"]
    A -- "Sim" --> B{"ACTIVE = True?"}
    B -- "Não" --> B1["Métrica abaixo do activation<br/>ou fonte devolvendo 0:<br/>confira a métrica de verdade"]
    B -- "Sim" --> C{"HPA keda-hpa-… existe<br/>e TARGETS ≠ unknown?"}
    C -- "unknown" --> C1["APIService external.metrics<br/>indisponível / metrics-apiserver com erro"]
    C -- "ok" --> D{"Réplicas pedidas > réplicas existentes?"}
    D -- "Sim" --> D1["Pods Pending: falta nó/quota<br/>ou maxReplicaCount atingido<br/>ou behavior limitando a velocidade"]
    D -- "Não" --> D2["Workload escalou: gargalo<br/>está na app (prefetch, partições)"]
```

| Sintoma | Causa provável | Ação |
|---------|----------------|------|
| `ScaledObject` `READY=False` | Credencial errada, host inacessível, fila inexistente, query inválida | `kubectl describe scaledobject` + logs do operator |
| HPA com `<unknown>` nas métricas | `APIService v1beta1.external.metrics.k8s.io` indisponível ou conflito com outro adapter | `kubectl get apiservice`; logs do metrics-apiserver |
| Não sai do zero | `activationValue` alto, fonte retornando 0, ou trigger só `cpu/memory` | Confira o valor real da fonte e o limiar |
| Não volta a zero | `cooldownPeriod` ainda correndo, ou métrica nunca chega a 0 (mensagens "presas"/DLQ, consumidores sem ack) | Verifique a fila e o ack |
| Escala e desce sem parar (flapping) | `behavior` agressivo, alvo muito baixo, `cooldown` curto | `scaleDown.stabilizationWindowSeconds`, aumente o alvo |
| Webhook recusa o `ScaledObject` | Já existe HPA no alvo, ou outro `ScaledObject` apontando para o mesmo workload | Remova o HPA/duplicado |
| `no matches for kind "ScaledObject"` | CRD do KEDA não instalado | Instale o KEDA antes ([03](03-instalacao.md)) |
| `Helm upgrade` redefine réplicas | Deployment com `replicas` fixo | Omitir `replicas` com KEDA ativo |
| Ocupa o máximo e a fila não baixa | Gargalo downstream, prefetch alto, partições insuficientes | Escalar a dependência / ajustar o consumidor |

# 9. Checklist de produção

**Instalação**
- [ ] Versão do KEDA fixa, compatível com o cluster; upgrade testado em hml
- [ ] Operator com 2 réplicas, PDB, `requests` e `priorityClassName`
- [ ] Métricas Prometheus + alertas de erro de scaler
- [ ] Autoscaler de nós configurado

**Cada ScaledObject**
- [ ] `maxReplicaCount` explícito e coerente com a dependência
- [ ] `minReplicaCount` conforme o SLA (0 só se tolera cold start)
- [ ] Alvo calculado a partir do throughput medido
- [ ] `fallback` e `behavior` definidos
- [ ] Credenciais por `TriggerAuthentication` (identidade de workload, quando possível), com permissão mínima
- [ ] Sem HPA nativo concorrente; `replicas` fora do Deployment

**Aplicação**
- [ ] Graceful shutdown (`SIGTERM`) e `terminationGracePeriodSeconds` adequados
- [ ] Consumidores idempotentes
- [ ] Tarefas longas em `ScaledJob`
- [ ] Cold start medido e aceitável

Fim do módulo 14. Manifestos de prática em [`exemplo/`](exemplo/README.md).
