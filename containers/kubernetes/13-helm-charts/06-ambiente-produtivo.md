# 06 — Helm em ambiente produtivo

Em produção o foco muda de *velocidade* para **previsibilidade, segurança, disponibilidade e capacidade de voltar atrás**. Arquivo de referência: [`exemplo/envs/values-prod.yaml`](exemplo/envs/values-prod.yaml).

## Índice

1. [Princípios](#1-princípios)
2. [Versionamento e imutabilidade](#2-versionamento-e-imutabilidade)
3. [Alta disponibilidade](#3-alta-disponibilidade)
4. [Segredos](#4-segredos)
5. [Segurança do workload](#5-segurança-do-workload)
6. [Recursos e autoscaling](#6-recursos-e-autoscaling)
7. [Deploy seguro](#7-deploy-seguro)
8. [Rollback](#8-rollback)
9. [Permissões e controle de acesso](#9-permissões-e-controle-de-acesso)
10. [Observabilidade do deploy](#10-observabilidade-do-deploy)
11. [Anatomia do values-prod.yaml do exemplo](#11-anatomia-do-values-prodyaml-do-exemplo)
12. [Checklist de produção](#12-checklist-de-produção)

---

# 1. Princípios

1. **Reprodutível**: o mesmo chart + os mesmos values = o mesmo resultado, sempre. Nada de `--set` manual no terminal de alguém.
2. **Auditável**: todo deploy sai de um commit Git, via pipeline, com autoria e aprovação rastreáveis.
3. **Imutável**: versões fixas de chart e imagem; nada de `latest`.
4. **Reversível**: todo deploy tem plano de rollback testado.
5. **Mínimo privilégio**: pipeline e aplicação só com as permissões necessárias.

# 2. Versionamento e imutabilidade

```mermaid
flowchart LR
    SRC["Código da app"] -- "CI: build + testes + scan" --> IMG["Imagem<br/>app:1.27.3 / sha256:…"]
    CHSRC["Fonte do chart"] -- "CI: lint + package" --> CHP["Chart web-app-0.4.2.tgz<br/>(OCI/registry)"]
    IMG --> DEP["helm upgrade<br/>--version 0.4.2<br/>--set image.digest=sha256:…"]
    CHP --> DEP
    VP["values-prod.yaml<br/>(Git, PR aprovado)"] --> DEP
    DEP --> PROD["Release prod<br/>revisão N"]
```

- **Chart**: publique versões SemVer em um registry (OCI) e instale com `--version X.Y.Z` fixo. Não instale de uma pasta local em produção.
- **Imagem**: tag imutável de versão (`1.27.3`) ou, melhor, **digest** (`@sha256:…`), que garante byte a byte o que rodará. O template do exemplo aceita `image.digest`, que tem precedência sobre a tag.
- **Nunca `latest`** (ver [dúvida 001](../duvidas/001-onde-as-imagens-ficam-salvas.md): `latest` força `Always` e nós diferentes podem rodar versões diferentes).
- **Promova o artefato, não reconstrua**: a imagem/chart que passou em hml é o mesmo que vai a prod.

# 3. Alta disponibilidade

Recursos do chart de exemplo que entram em produção:

| Mecanismo | Configuração | Protege contra |
|-----------|--------------|----------------|
| **Múltiplas réplicas** | `autoscaling.minReplicas: 3` | Queda de um pod/nó |
| **RollingUpdate sem indisponibilidade** | `strategy.maxUnavailable: 0`, `maxSurge: 1` | Downtime no deploy |
| **Readiness probe** | `readinessProbe` | Tráfego chegando em pod que ainda não está pronto |
| **Liveness / Startup probe** | `livenessProbe`, `startupProbe` | Pod travado; app lenta para iniciar |
| **PodDisruptionBudget** | `pdb.minAvailable: 2` | `kubectl drain`/upgrade de nós derrubando tudo |
| **Topology spread** | `topologySpreadConstraints` por zona e nó | Falha de zona de disponibilidade / de um nó |
| **HPA ou KEDA** | `autoscaling.enabled` / `keda.enabled` | Picos de carga |

```mermaid
flowchart TB
    LB["Ingress / Load Balancer"] --> SVC["Service web-app"]
    SVC --> P1 & P2 & P3
    subgraph AZA["Zona A"]
        subgraph N1["Nó 1"]
            P1["Pod 1"]
        end
    end
    subgraph AZB["Zona B"]
        subgraph N2["Nó 2"]
            P2["Pod 2"]
        end
    end
    subgraph AZC["Zona C"]
        subgraph N3["Nó 3"]
            P3["Pod 3"]
        end
    end
    PDB["PDB: minAvailable 2"] -. "limita evictions simultâneas" .-> P1 & P2 & P3
    HPA["HPA / KEDA<br/>3 a 10 réplicas"] -. "escala" .-> SVC
```

> **PDB mal configurado trava drains.** `minAvailable` igual ao número de réplicas impede qualquer eviction. Em um Deployment com `minReplicas: 3`, `minAvailable: 2` (ou `maxUnavailable: 1`) é correto.

# 4. Segredos

**Regra: segredo nunca vai em `values*.yaml` nem em `--set`**, porque:
- fica no Git (histórico imutável);
- fica gravado no Secret de release `sh.helm.release.v1…` do cluster;
- aparece em logs de pipeline.

O chart apenas **referencia** um Secret já existente: `existingSecret: web-app-prod-secrets` → `envFrom.secretRef`. Quem cria esse Secret:

| Opção | Como funciona | Quando escolher |
|-------|---------------|-----------------|
| **External Secrets Operator** | Sincroniza do cofre (Vault, AWS SM, GCP SM, Azure KV) para um Secret K8s | **Padrão recomendado** em nuvem; segredo nunca está no Git |
| **Secrets Store CSI Driver** | Monta o segredo do cofre como volume | Quando não quer o Secret K8s persistido |
| **Sealed Secrets** | Segredo criptografado com chave do cluster, versionável no Git | GitOps simples sem cofre externo |
| **SOPS + helm-secrets** | Arquivo de values criptografado no Git | Equipes pequenas, sem cofre |
| `kubectl create secret` manual | Criado uma vez à mão | Só para estudo; não é auditável |

```mermaid
flowchart LR
    VAULT[("Cofre<br/>Vault / AWS SM")] -- "sincroniza" --> ESO["External Secrets Operator"]
    ESO --> SEC["Secret web-app-prod-secrets"]
    CH["Chart web-app<br/>existingSecret: web-app-prod-secrets"] -- "envFrom.secretRef" --> POD["Pod"]
    SEC --> POD
```

Habilite também **encryption at rest** do etcd para Secrets e restrinja RBAC de leitura de Secrets (incluindo os de release do Helm).

# 5. Segurança do workload

Defaults do `values.yaml` do exemplo (já ativos em prod):

```yaml
podSecurityContext:
  runAsNonRoot: true          # não roda como root
  runAsUser: 101
  seccompProfile: { type: RuntimeDefault }
securityContext:
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true   # rootfs imutável (só /tmp via emptyDir)
  capabilities: { drop: ["ALL"] }
serviceAccount:
  automount: false            # não monta token da API se a app não precisa
```

Complementos fora do chart: **Pod Security Admission** em modo `restricted` no namespace, **NetworkPolicy** (default deny + permitir só o necessário), imagens de **registry privado com scan** de vulnerabilidades e assinatura (cosign), e uma `ServiceAccount` própria com RBAC mínimo.

# 6. Recursos e autoscaling

- **Sempre defina `requests`** (o scheduler e o HPA dependem deles) e **`limits` de memória** (evita OOM no nó inteiro).
- **Limite de CPU** é discutível: CPU é compressível e um limite baixo causa *throttling* mesmo com CPU sobrando no nó. Muitas equipes usam apenas `requests` de CPU. O exemplo segue assim, com limite só de memória.
- Dimensione com **dados reais** (métricas de uso em hml/prod), não com chute. Revise periodicamente (VPA em modo recomendação ajuda).
- HPA por CPU (`autoscaling.enabled`) é suficiente para cargas CPU-bound. Para filas, eventos, cron ou métricas externas use [KEDA](../14-keda/README.md) (`keda.enabled`). **Nunca os dois juntos** (o template falha de propósito se você tentar).
- Com autoscaler ativo, o template **omite `spec.replicas`** do Deployment, senão cada `helm upgrade` redefiniria as réplicas e derrubaria o escalonamento.

# 7. Deploy seguro

Comando padrão de produção:

```bash
helm upgrade --install web-app oci://registry.exemplo.com/charts/web-app \
  --version 0.4.2 \
  -n prod \
  -f envs/values-prod.yaml \
  --set image.digest=sha256:3f1c… \
  --atomic --timeout 5m \
  --history-max 15
```

| Flag | Por quê |
|------|---------|
| `--version` | Chart fixo e rastreável |
| `-f values-prod.yaml` | Configuração versionada |
| `--set image.digest` | Único `--set` aceitável: valor injetado pela pipeline, nunca digitado |
| `--atomic` | Se o rollout não ficar saudável no `--timeout`, **reverte sozinho** |
| `--timeout` | Maior que `initialDelay + startup + tempo do rollout` |
| `--history-max` | Revisões disponíveis para rollback |

Fluxo recomendado na pipeline:

```mermaid
flowchart LR
    A["Merge na main"] --> B["Build + testes + scan<br/>da imagem"]
    B --> C["Deploy automático<br/>em dev"]
    C --> D["Deploy em hml<br/>+ helm test + testes E2E/carga"]
    D --> E{"Aprovação<br/>manual / change"}
    E --> F["helm diff<br/>(revisão do que muda)"]
    F --> G["helm upgrade --atomic<br/>em prod"]
    G --> H["helm test + smoke +<br/>monitorar métricas"]
    H -- "degradou" --> R["helm rollback"]
```

- Rode **`helm diff upgrade`** antes e publique o resultado na revisão: ninguém aprova às cegas.
- Para estratégias mais avançadas (canary, blue/green, rollout progressivo com análise automática) use **Argo Rollouts** ou **Flagger**, que substituem o `Deployment` do chart por um `Rollout`.
- Faça mudanças de banco **retrocompatíveis** (expand/contract), pois durante o rolling update versões antiga e nova coexistem.

# 8. Rollback

Dois caminhos:

```bash
# A) Pelo Helm (rápido, para incidentes)
helm history web-app -n prod
helm rollback web-app <REVISÃO_BOA> -n prod --wait

# B) Pelo Git (correto a longo prazo)
git revert <commit-do-deploy>   # a pipeline reaplica a versão anterior
```

- O rollback do Helm devolve manifestos e values, **não dados**. Migrações destrutivas não voltam.
- Em GitOps, o `helm rollback` manual será **desfeito pelo Argo/Flux** (eles reconciliam com o Git). Use `git revert`.
- **Ensaie o rollback em hml** regularmente.

# 9. Permissões e controle de acesso

- A pipeline usa uma credencial/ServiceAccount **restrita ao namespace** `prod`, com RBAC para os recursos que o chart cria (e Secrets de release).
- Humanos **não** fazem `helm upgrade` em prod do notebook; o acesso de escrita é da pipeline (acesso *break-glass* auditado para emergência).
- Proteja a branch/arquivos `envs/values-prod.yaml` com *CODEOWNERS* e revisão obrigatória.

# 10. Observabilidade do deploy

- Anote o release com dados de rastreio (`podAnnotations`: commit, pipeline).
- Dashboard de deploy cruzado com métricas (taxa de erro, latência, saturação): a pipeline só dá o deploy como concluído após uma janela de observação.
- Alertas em `kube_deployment_status_replicas_unavailable`, reinícios de pod, `ImagePullBackOff`, HPA no máximo por muito tempo.
- Guarde `helm get manifest`/`helm get values` de cada deploy como artefato de auditoria.

# 11. Anatomia do values-prod.yaml do exemplo

| Trecho | Objetivo |
|--------|----------|
| `image.tag: "1.27.3-alpine"` | Versão fixa (ideal: `--set image.digest` da pipeline) |
| `existingSecret` | Segredos vindos de fora do chart |
| `ingress` + `tls` + annotation `ssl-redirect` | HTTPS obrigatório |
| `resources` com limite só de memória | Previsibilidade sem throttling de CPU |
| `autoscaling` 3→10 a 65% CPU | Escala com folga (65% deixa margem para picos) |
| `pdb.minAvailable: 2` | Drain seguro |
| `startupProbe` | Evita que liveness mate app lenta na partida |
| `topologySpreadConstraints` | Réplicas distribuídas por zona e nó |

Veja o resultado renderizado:

```bash
cd exemplo
helm template web-app web-app -f envs/values-prod.yaml | less
```

# 12. Checklist de produção

**Release**
- [ ] Chart versionado (SemVer), publicado em registry, instalado com `--version`
- [ ] Imagem por tag imutável ou digest; nunca `latest`
- [ ] Deploy só via pipeline, a partir de commit aprovado
- [ ] `--atomic --timeout` e `--history-max` definidos
- [ ] `helm diff` revisado antes de aplicar

**Disponibilidade**
- [ ] ≥ 2-3 réplicas; `maxUnavailable: 0`
- [ ] Readiness, liveness e (se preciso) startup probes corretas
- [ ] PDB coerente com o número de réplicas
- [ ] Topology spread por zona/nó
- [ ] HPA/KEDA com `min`/`max` definidos

**Segurança**
- [ ] Nenhum segredo em values/`--set`/Git
- [ ] `runAsNonRoot`, `readOnlyRootFilesystem`, `drop ALL`, seccomp
- [ ] NetworkPolicy, Pod Security `restricted`, RBAC mínimo
- [ ] Imagens escaneadas e (idealmente) assinadas

**Operação**
- [ ] `requests`/`limits` baseados em métricas reais
- [ ] Rollback testado em hml
- [ ] Alertas e dashboards ligados ao deploy
- [ ] Runbook de incidente com os comandos de rollback

Próximo: [07 — Dependências, repositórios e OCI](07-dependencias-repositorios-e-oci.md)
