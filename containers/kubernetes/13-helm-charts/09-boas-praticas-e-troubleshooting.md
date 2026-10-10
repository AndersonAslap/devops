# 09 — Boas práticas e troubleshooting

## Índice

1. [Boas práticas ao escrever charts](#1-boas-práticas-ao-escrever-charts)
2. [Boas práticas ao operar releases](#2-boas-práticas-ao-operar-releases)
3. [Anti-padrões](#3-anti-padrões)
4. [Troubleshooting: árvore de decisão](#4-troubleshooting-árvore-de-decisão)
5. [Erros comuns e soluções](#5-erros-comuns-e-soluções)
6. [Glossário rápido](#6-glossário-rápido)

---

# 1. Boas práticas ao escrever charts

**Estrutura e interface**
- Labels padrão `app.kubernetes.io/*` em todos os recursos (via helper). `selectorLabels` **somente** com `name` e `instance`, pois selector de Deployment é imutável.
- Nomes via helper `fullname` truncado em 63 caracteres.
- Values **agrupados e aninhados**; booleano `enabled` para recursos opcionais; nomes em `camelCase`.
- Documente **cada value** com comentário no `values.yaml` (ou use `helm-docs`).
- Escreva `values.schema.json`: tipos, enums, obrigatórios.
- Não mude nome/estrutura de um value sem subir **MAJOR** e documentar a migração.

**Templates**
- Use `include` com `nindent`, nunca `template`.
- Use `with`/`if` para blocos opcionais; não gere chaves vazias (`resources: {}`) desnecessárias.
- Use `quote` em valores de ConfigMap/env (evita `true`/`123` virando tipo errado no YAML).
- Use `required` e `fail` para erros claros em vez de manifesto inválido.
- Evite lógica complexa no template: se está difícil de ler, é sinal de que o value está mal modelado.
- Prefixe named templates com o nome do chart.
- Não use funções não determinísticas (`randAlphaNum`, `now`) em recursos que precisam permanecer estáveis.

**Padrões de Kubernetes**
- `checksum/config` annotation para recarregar pods quando ConfigMap muda.
- Omita `replicas` quando há autoscaler.
- Defaults seguros: `runAsNonRoot`, `readOnlyRootFilesystem`, `drop ALL`, `seccomp RuntimeDefault`.
- `requests` e `limits` com defaults conservadores; probes configuráveis.
- Disponibilize `podAnnotations`, `podLabels`, `nodeSelector`, `tolerations`, `affinity`, `topologySpreadConstraints` e `imagePullSecrets` (os "pontos de extensão" que todo consumidor acaba precisando).
- `kubeVersion` no `Chart.yaml` quando usa APIs recentes.

**Qualidade**
- `helm lint --strict` + `helm template` + `kubeconform` em todo PR, para **todos** os `values-*.yaml`.
- `helm-unittest` para lógica de template; `chart-testing` (`ct install`) em kind.
- `helm test` com smoke test.
- SemVer e CHANGELOG; versão do chart sobe a cada alteração.

# 2. Boas práticas ao operar releases

- **`helm upgrade --install`** em automação (idempotente).
- **`--atomic --timeout`** em produção; `--wait` sempre.
- **Declare tudo em arquivos**; evite `--set` manual (exceção: tag/digest injetados pela pipeline).
- **Nunca use `--reuse-values`**; informe os `-f` em toda execução.
- **`helm diff`** antes de aplicar em prod.
- **Namespace explícito** (`-n`) e um release por serviço por namespace.
- **Segredos fora dos values** (ver [06](06-ambiente-produtivo.md#4-segredos)).
- **Fixe versões** de chart e imagem; promova o mesmo artefato entre ambientes.
- **`--history-max`** suficiente para rollback, sem inchar o etcd.
- **Não edite à mão** recursos gerenciados pelo Helm (`kubectl edit`): na próxima revisão a mudança será sobrescrita, ou conflitará.
- **Um único mecanismo de deploy por recurso** (Helm *ou* kubectl *ou* GitOps).
- **Backup do estado**: o Git (chart + values) já é; para clusters, ferramentas como Velero.

# 3. Anti-padrões

| Anti-padrão | Por que é ruim | Faça assim |
|-------------|----------------|------------|
| Um chart por ambiente (cópias) | Divergência, manutenção N× | Um chart + `values-<env>.yaml` |
| `values-prod.yaml` copia `values.yaml` inteiro | Esconde o que realmente difere; defaults novos nunca chegam | Só as diferenças |
| `image.tag: latest` | Não reprodutível; rollback sem sentido | Tag de versão / digest |
| Senha em `values.yaml` ou `--set` | Vai ao Git, ao release Secret e ao log | `existingSecret` + cofre |
| `helm install` em prod do notebook | Não auditável, sem revisão | Pipeline/GitOps |
| `--reuse-values` | Ignora novos defaults, estado "invisível" | `-f` explícito |
| `replicas` fixo com HPA | Cada upgrade reseta a escala | Omitir `replicas` com autoscaler |
| `helm.sh/hook` para tudo | Lógica oculta do ciclo de vida, difícil de depurar | Hooks só para migração/testes |
| Subchart de banco em prod | Ciclo de vida diferente (backup, upgrade) | Banco gerenciado / operator |
| Templates cheios de `if env == "prod"` | Chart conhece ambientes | Parametrize por feature em values |
| Mudar chart sem subir `version` | Registry/caches servem a versão antiga | Bump automático/obrigatório na CI |
| `kubectl apply` e `helm` no mesmo recurso | Conflito de ownership | Escolha um dono |

# 4. Troubleshooting: árvore de decisão

```mermaid
flowchart TD
    S["Algo deu errado"] --> Q1{"Falhou ANTES de<br/>criar recursos?"}
    Q1 -- "Sim: erro de template/schema/YAML" --> A1["helm lint --strict<br/>helm template --debug<br/>(seção 5.1 e 5.2)"]
    Q1 -- "Não" --> Q2{"helm status mostra<br/>failed / pending?"}
    Q2 -- "pending-upgrade/install<br/>(operação travada)" --> A2["helm history + rollback<br/>(seção 5.5)"]
    Q2 -- "failed (timeout/wait)" --> Q3["kubectl get pods; describe; logs<br/>(o problema está no K8s, não no Helm)"]
    Q2 -- "deployed, mas app errada" --> Q4["helm get values / manifest<br/>comparar com o esperado"]
    Q3 --> A3["ImagePullBackOff, CrashLoopBackOff,<br/>Pending: veja comandos.md"]
```

Sequência de investigação:

```bash
helm status web-app -n prod                       # estado e revisão
helm history web-app -n prod                      # o que falhou e quando
helm get values web-app -n prod --all             # values efetivos
helm get manifest web-app -n prod | less          # YAML aplicado
kubectl -n prod get events --sort-by=.lastTimestamp | tail -20
kubectl -n prod describe deploy/web-app
kubectl -n prod get pods -l app.kubernetes.io/instance=web-app
kubectl -n prod logs deploy/web-app --tail=100
```

Lembre: quando o Helm retorna `timed out waiting for the condition`, o erro **não é do Helm**; ele só ficou esperando algo que nunca ficou pronto. Investigue o Pod.

# 5. Erros comuns e soluções

**5.1 `YAML parse error` / `error converting YAML to JSON`**
Indentação quebrada por `nindent`/`indent` ausente ou número errado. `helm template --debug` mostra o YAML gerado com o erro; confira a linha apontada.

**5.2 `values don't meet the specifications of the schema`**
O `values.schema.json` rejeitou algo (tipo, enum, obrigatório). A mensagem indica o caminho do campo.

**5.3 `nil pointer evaluating interface {}.xxx`**
Acesso a um campo de um mapa que não existe (`.Values.a.b` quando `a` não foi definido). Defina o default em `values.yaml` ou proteja: `{{ if .Values.a }}{{ .Values.a.b }}{{ end }}` / `dig "a" "b" "" .Values`.

**5.4 `rendered manifests contain a resource that already exists. Unable to continue with install` / `invalid ownership metadata`**
O recurso existe e **não pertence** a este release. Opções: remover o recurso manual; ou "adotar" no Helm adicionando:
```bash
kubectl -n prod label    <tipo>/<nome> app.kubernetes.io/managed-by=Helm
kubectl -n prod annotate <tipo>/<nome> meta.helm.sh/release-name=web-app meta.helm.sh/release-namespace=prod
```

**5.5 `another operation (install/upgrade/rollback) is in progress`**
Um release ficou em `pending-*` (pipeline cancelada no meio). Solução:
```bash
helm history web-app -n prod
helm rollback web-app <última-revisão-boa> -n prod
# último recurso (release nunca teve sucesso): helm uninstall web-app -n prod
```

**5.6 `UPGRADE FAILED: ... field is immutable`**
Mudou campo imutável (ex.: `spec.selector` do Deployment, `spec.clusterIP`). É por isso que `selectorLabels` não deve conter versão. Solução: recriar o recurso (`kubectl delete deploy/web-app` e novo upgrade; implica *downtime*) ou migrar com *blue/green*.

**5.7 `Error: INSTALLATION FAILED: cannot re-use a name that is still in use`**
O release já existe. Use `helm upgrade --install`.

**5.8 Mudei o ConfigMap/values e os Pods não reiniciaram**
O Kubernetes não reinicia pods quando ConfigMap muda. Use a annotation `checksum/config` (já no exemplo) ou `kubectl rollout restart`.

**5.9 `timed out waiting for the condition`**
Pods não ficaram `Ready`: `ImagePullBackOff` (imagem/credencial), `CrashLoopBackOff` (veja `kubectl logs --previous`), `Pending` (sem recursos/afinidade), readiness probe falhando, PDB/quota. Aumente `--timeout` só se for realmente lento.

**5.10 `no matches for kind "ScaledObject" in version "keda.sh/v1alpha1"`**
O CRD do KEDA não está instalado no cluster. Instale o KEDA antes ([módulo 14](../14-keda/README.md)).

**5.11 `Error: UPGRADE FAILED: "web-app" has no deployed releases`**
O primeiro install falhou e o release ficou `failed`. `helm uninstall` e instale de novo (ou `helm upgrade --install` após corrigir).

**5.12 Diff constante / drift no GitOps**
Funções não determinísticas (`randAlphaNum`), campos que controllers mutam (`replicas` com HPA), anotações injetadas. Use `ignoreDifferences` (Argo) e remova aleatoriedade dos templates.

**5.13 Release Secret enorme / `Request entity too large`**
O release (chart + values + manifesto) tem limite de ~1 MiB por Secret. Reduza arquivos grandes no chart (use `.helmignore`), CRDs gigantes na pasta `crds/` ou divida o chart.

# 6. Glossário rápido

| Termo | Significado |
|-------|-------------|
| **Chart** | Pacote Helm (templates + values + metadados) |
| **Release** | Instalação nomeada de um chart num namespace |
| **Revision** | Versão sequencial de um release |
| **Values** | Parâmetros que preenchem os templates |
| **Subchart** | Chart que é dependência de outro |
| **Hook** | Recurso executado em momento do ciclo de vida (`pre-upgrade` etc.) |
| **Named template** | Função de template (`define`/`include`) |
| **OCI** | Formato de registry de artefatos (imagens e charts) |
| **Drift** | Diferença entre o estado no Git/Helm e o real no cluster |
| **3-way merge** | Comparação antigo × novo × real usada no upgrade |

Fim do módulo 13. Continue em [14 — KEDA](../14-keda/README.md).
