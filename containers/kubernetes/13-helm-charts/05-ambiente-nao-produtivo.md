# 05 — Helm em ambiente não produtivo (dev / hml / preview)

Objetivo dos ambientes não produtivos: **feedback rápido, custo baixo e ser parecido o bastante com produção para os testes valerem**. Arquivos de referência: [`exemplo/envs/values-dev.yaml`](exemplo/envs/values-dev.yaml) e [`values-hml.yaml`](exemplo/envs/values-hml.yaml).

## Índice

1. [Tipos de ambiente e o que muda em cada um](#1-tipos-de-ambiente-e-o-que-muda-em-cada-um)
2. [Estratégia: um chart, vários values](#2-estratégia-um-chart-vários-values)
3. [Dev: configuração e fluxo de trabalho](#3-dev-configuração-e-fluxo-de-trabalho)
4. [Hml/Staging: o ensaio geral](#4-hmlstaging-o-ensaio-geral)
5. [Preview environments (um por Pull Request)](#5-preview-environments-um-por-pull-request)
6. [Validação local antes do cluster](#6-validação-local-antes-do-cluster)
7. [Isolamento: namespaces, quotas e custo](#7-isolamento-namespaces-quotas-e-custo)
8. [Segredos em ambiente não produtivo](#8-segredos-em-ambiente-não-produtivo)
9. [Armadilhas](#9-armadilhas)
10. [Checklist](#10-checklist)

---

# 1. Tipos de ambiente e o que muda em cada um

| Aspecto | Dev | Hml / Staging | Prod |
|---------|-----|---------------|------|
| Objetivo | Desenvolver e depurar | Validar release candidato | Atender usuários |
| Réplicas | 1 | 2 (≈ prod) | 3+ com HPA/KEDA |
| Tag da imagem | Pode ser mutável | **Imutável**, a mesma que irá a prod | Imutável/digest |
| `pullPolicy` | `Always` | `IfNotPresent` | `IfNotPresent` |
| Recursos | Mínimos (barato) | Próximos de prod | Dimensionados com dados reais |
| PDB / spread / HA | Não | Sim (para testar o comportamento) | Sim |
| TLS/Ingress | Opcional, host interno | Igual a prod, domínio de hml | Domínio real |
| Log level | `debug` | `info` | `warn`/`info` |
| Dados | Sintéticos | Anonimizados/sintéticos | Reais |
| Deploy | Automático a cada commit | Automático na branch principal/tag | **Com aprovação** |

Princípio: **hml deve ser o mais fiel possível a prod** (mesmas versões de chart, mesmas features ligadas), mudando apenas escala, domínio e credenciais. Bugs "só acontecem em produção" vêm quase sempre de hml ser diferente demais.

# 2. Estratégia: um chart, vários values

```mermaid
flowchart TB
    CH["📦 Chart web-app (mesma versão em todos os ambientes)"]
    CH --> D["values.yaml (defaults)<br/>+ values-dev.yaml"]
    CH --> H["values.yaml (defaults)<br/>+ values-hml.yaml"]
    CH --> P["values.yaml (defaults)<br/>+ values-prod.yaml"]
    D --> RD["Release web-app<br/>namespace dev"]
    H --> RH["Release web-app<br/>namespace hml"]
    P --> RP["Release web-app<br/>namespace prod"]
```

Regras:

1. **O chart nunca muda por ambiente.** Se você sente falta de um `if env == dev` nos templates, falta um parâmetro em `values.yaml`.
2. Cada `values-<env>.yaml` contém **só as diferenças** em relação ao default (nada de copiar o arquivo inteiro).
3. O arquivo de ambiente fica **versionado em Git** e a promoção é um Pull Request (veja [08](08-cicd-e-gitops.md)).

# 3. Dev: configuração e fluxo de trabalho

```bash
# Deploy/atualização em dev
helm upgrade --install web-app ./web-app \
  -n dev --create-namespace \
  -f envs/values-dev.yaml \
  --wait --timeout 3m

# Ver o resultado
kubectl -n dev get deploy,pods,svc,ingress
helm -n dev status web-app
```

Ciclo de iteração rápido:

```mermaid
flowchart LR
    A["Edita template/values"] --> B["helm lint + helm template"]
    B --> C["helm upgrade --install"]
    C --> D["kubectl get / logs / port-forward"]
    D --> E{"OK?"}
    E -- "Não" --> A
    E -- "Sim" --> F["Commit + PR"]
```

Dicas para dev:

- **`kubectl port-forward`** evita depender de Ingress/DNS: `kubectl -n dev port-forward svc/web-app 8080:80`.
- **`helm template | kubectl apply --dry-run=server -f -`** valida contra a API real sem criar nada.
- Recursos baixos e `replicaCount: 1` deixam o cluster de dev (geralmente pequeno) livre.
- Para app que muda a cada commit, publique tags únicas (hash do commit) mesmo em dev; evita o "será que o cluster pegou a imagem nova?".
- Ferramentas de inner-loop (Skaffold, Tilt, DevSpace) usam Helm por baixo e fazem *build + deploy* automático ao salvar.

# 4. Hml/Staging: o ensaio geral

`values-hml.yaml` liga os mesmos recursos de prod (HPA, PDB, TLS) em escala menor, de propósito:

- **Testa o HPA/KEDA** com carga controlada (k6, hey).
- **Testa o PDB** durante um `kubectl drain`.
- **Testa o rollout/rollback** exatamente como será em prod.
- Valida **migrações de hooks** com uma cópia (anonimizada) dos dados.

A mesma imagem (mesma tag/digest) que passou em hml é a que vai para prod: **build once, deploy many**. Nunca reconstrua a imagem para produção.

# 5. Preview environments (um por Pull Request)

Um release **efêmero por PR** permite que revisores testem a mudança isolada. O Helm facilita porque o release name e o namespace são parametrizáveis:

```bash
PR=42
helm upgrade --install web-app-pr${PR} ./web-app \
  -n preview-pr${PR} --create-namespace \
  -f envs/values-dev.yaml \
  --set image.tag=pr-${PR}-${GIT_SHA} \
  --set "ingress.hosts[0].host=pr${PR}.preview.example.com" \
  --set "ingress.hosts[0].paths[0].path=/" \
  --set "ingress.hosts[0].paths[0].pathType=Prefix" \
  --wait

# Ao fechar/mergear o PR:
helm uninstall web-app-pr${PR} -n preview-pr${PR}
kubectl delete namespace preview-pr${PR}
```

Cuidados: aplique **ResourceQuota** por namespace, **TTL/limpeza automática** (job que apaga previews antigos) e use dados sintéticos.

# 6. Validação local antes do cluster

Quanto mais cedo o erro aparece, mais barato. Em ordem:

```bash
# 1. Sintaxe e boas práticas do chart (com os values do ambiente!)
helm lint ./web-app --strict -f envs/values-dev.yaml

# 2. Renderização (pega erros de template e do values.schema.json)
helm template web-app ./web-app -f envs/values-dev.yaml > /tmp/render.yaml

# 3. Validação dos manifestos contra o schema da API do Kubernetes (sem cluster)
kubeconform -strict -summary /tmp/render.yaml        # https://github.com/yannh/kubeconform

# 4. Validação contra o API server real (precisa de cluster)
helm upgrade --install web-app ./web-app -n dev -f envs/values-dev.yaml --dry-run=server

# 5. Diferença para o que está rodando
helm diff upgrade web-app ./web-app -n dev -f envs/values-dev.yaml
```

Faça os passos 1-3 rodarem em **todo Pull Request**, para **todos os arquivos `values-*.yaml`** (um chart pode estar válido em dev e quebrar em prod).

Cluster local para testar de verdade: [kind](https://kind.sigs.k8s.io/) ou minikube. O [exemplo](exemplo/README.md) explica o passo a passo.

# 7. Isolamento: namespaces, quotas e custo

- **Um namespace por ambiente** (`dev`, `hml`) no mesmo cluster não produtivo; **cluster separado de produção** (blast radius e permissões distintas).
- `ResourceQuota` e `LimitRange` por namespace evitam que um release desgovernado consuma o cluster.
- Desligue ambientes fora do expediente (`replicaCount: 0` ou scale-to-zero com [KEDA](../14-keda/README.md) + cron) para economizar.
- Use `helm list -A` periodicamente para achar releases esquecidos.

# 8. Segredos em ambiente não produtivo

Mesmo em dev, **não commite segredos reais** em `values-dev.yaml`. Opções, da mais simples à mais robusta:

1. `kubectl create secret generic web-app-dev-secrets --from-literal=...` e `existingSecret: web-app-dev-secrets` no values.
2. Sealed Secrets/SOPS (segredo criptografado versionado no Git).
3. External Secrets Operator lendo de um cofre (Vault, AWS Secrets Manager…), o mesmo mecanismo de prod ([06](06-ambiente-produtivo.md#4-segredos)).

Usar o **mesmo mecanismo em todos os ambientes** evita descobrir só em produção que o fluxo de segredos não funciona.

# 9. Armadilhas

| Problema | Causa | Solução |
|----------|-------|---------|
| "Funciona em dev, quebra em prod" | Dev muito diferente de prod (ex.: sem TLS, sem `readOnlyRootFilesystem`) | Mantenha os defaults seguros e só relaxe o necessário; hml ≈ prod |
| Pod não pega imagem nova | Tag mutável com `IfNotPresent` | Tag única por build ou `pullPolicy: Always` em dev |
| Upgrade ignora o values novo | Uso de `--reuse-values` | Sempre passe `-f` explicitamente |
| `helm install` falha: "cannot re-use a name" | Release já existe | Use `upgrade --install` |
| Namespaces/preview esquecidos | Sem limpeza | Job de TTL + `helm list -A` |
| Lint passa, deploy falha | Lint só com `values.yaml` padrão | Lint com `-f` de **cada** ambiente |

# 10. Checklist

- [ ] Chart único; diferenças só em `values-<env>.yaml`
- [ ] `helm lint --strict` + `helm template` + `kubeconform` na CI para todos os ambientes
- [ ] Hml com as mesmas features de prod ligadas
- [ ] Mesma imagem (tag/digest) promovida de hml para prod
- [ ] Sem segredos em arquivos de values
- [ ] Quotas por namespace e limpeza de ambientes efêmeros
- [ ] `--wait` (e `helm test`) no deploy automatizado

Próximo: [06 — Ambiente produtivo](06-ambiente-produtivo.md)
