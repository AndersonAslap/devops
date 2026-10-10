# 02 — Anatomia de um Chart

Cada arquivo abaixo existe no chart de exemplo: [`exemplo/web-app/`](exemplo/web-app).

## Índice

1. [Estrutura completa](#1-estrutura-completa)
2. [Chart.yaml](#2-chartyaml)
3. [values.yaml](#3-valuesyaml)
4. [values.schema.json](#4-valuesschemajson)
5. [templates/](#5-templates)
6. [_helpers.tpl](#6-_helperstpl)
7. [NOTES.txt](#7-notestxt)
8. [templates/tests/](#8-templatestests)
9. [charts/ e Chart.lock](#9-charts-e-chartlock)
10. [crds/](#10-crds)
11. [.helmignore](#11-helmignore)
12. [Como os arquivos viram objetos no cluster](#12-como-os-arquivos-viram-objetos-no-cluster)
13. [Criando um chart do zero](#13-criando-um-chart-do-zero)

---

# 1. Estrutura completa

```text
meu-chart/
├── Chart.yaml             ← metadados e versão (OBRIGATÓRIO)
├── values.yaml            ← valores padrão (OBRIGATÓRIO na prática)
├── values.schema.json     ← valida os values (opcional, recomendado)
├── .helmignore            ← o que não entra no pacote
├── Chart.lock             ← versões travadas das dependências (gerado)
├── charts/                ← subcharts / dependências baixadas
├── crds/                  ← CRDs instalados antes dos templates
├── README.md / LICENSE    ← documentação
└── templates/
    ├── _helpers.tpl       ← funções reutilizáveis (não gera manifesto)
    ├── NOTES.txt          ← mensagem exibida após install/upgrade
    ├── deployment.yaml
    ├── service.yaml
    ├── …
    └── tests/
        └── test-connection.yaml
```

```mermaid
flowchart TB
    subgraph IN["Entradas do Helm"]
        CY["Chart.yaml<br/>.Chart.*"]
        VY["values.yaml + -f + --set<br/>.Values.*"]
        RT["Contexto do release<br/>.Release.* .Capabilities.*"]
    end
    TPL["templates/*.yaml + _helpers.tpl<br/>(motor Go template + Sprig)"]
    OUT["Manifestos Kubernetes (YAML puro)"]
    CY --> TPL
    VY --> TPL
    RT --> TPL
    TPL --> OUT
    OUT --> K8S["kube-apiserver"]
```

# 2. Chart.yaml

Arquivo de identidade do chart ([exemplo/web-app/Chart.yaml](exemplo/web-app/Chart.yaml)):

```yaml
apiVersion: v2          # v2 = Helm 3 (v1 = Helm 2)
name: web-app
version: 0.1.0          # versão do CHART (SemVer)
appVersion: "1.27-alpine" # versão da APLICAÇÃO empacotada
type: application       # application (instalável) | library (só helpers)
```

**`version` ≠ `appVersion`** (confusão muito comum):

| Campo | Muda quando… | Exemplo |
|-------|--------------|---------|
| `version` | Você altera **templates/values** do chart (mesmo sem mexer na app) | `0.1.0` → `0.2.0` |
| `appVersion` | A aplicação empacotada tem nova versão | `1.27` → `1.28` |

Outros campos úteis: `description`, `keywords`, `maintainers`, `icon`, `kubeVersion` (ex.: `">=1.27.0-0"`, impede instalar em cluster incompatível), `dependencies`, `annotations`.

# 3. values.yaml

Define os **padrões** de todos os parâmetros do chart. Regras que seguimos no exemplo:

1. **Todo parâmetro tem um default** documentado com comentário.
2. Os defaults são **seguros** (ex.: `runAsNonRoot`, `readOnlyRootFilesystem`, `ingress.enabled: false`).
3. Estrutura **aninhada e agrupada** (`image.repository`, `image.tag`), não nomes planos gigantes.
4. Valores que ligam/desligam recursos são booleanos `enabled`.
5. Sem segredos.

Acesso nos templates: `{{ .Values.image.repository }}`.

# 4. values.schema.json

[JSON Schema](https://json-schema.org/) que o Helm aplica automaticamente em `install`, `upgrade`, `lint` e `template`. Falha **antes** de tocar no cluster:

```bash
$ helm template x web-app --set service.type=Foo
Error: values don't meet the specifications of the schema(s) ...
- service.type: service.type must be one of the following: "ClusterIP", "NodePort", "LoadBalancer"
```

É a melhor defesa contra typos em values de produção.

# 5. templates/

Cada arquivo (exceto os iniciados por `_`) é renderizado e vira um ou mais objetos Kubernetes. No exemplo:

| Arquivo | Cria | Condição |
|---------|------|----------|
| `deployment.yaml` | `Deployment` | sempre |
| `service.yaml` | `Service` | sempre |
| `serviceaccount.yaml` | `ServiceAccount` | `serviceAccount.create` |
| `configmap.yaml` | `ConfigMap` | se `config` não vazio |
| `ingress.yaml` | `Ingress` | `ingress.enabled` |
| `hpa.yaml` | `HorizontalPodAutoscaler` | `autoscaling.enabled` |
| `keda-scaledobject.yaml` | `ScaledObject` (KEDA) | `keda.enabled` |
| `pdb.yaml` | `PodDisruptionBudget` | `pdb.enabled` |
| `tests/test-connection.yaml` | `Pod` de teste (hook) | só em `helm test` |

Esse padrão de **recursos opcionais controlados por `enabled`** é o que permite um único chart servir dev (simples) e prod (completo).

# 6. _helpers.tpl

Arquivos com `_` no início **não geram manifesto**. Servem para declarar *named templates* (funções) com `define` e chamá-los com `include`:

```yaml
{{- define "web-app.selectorLabels" -}}
app.kubernetes.io/name: {{ include "web-app.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}
```

Uso: `{{- include "web-app.selectorLabels" . | nindent 6 }}`.

Por que existem: **evitar repetição** (labels idênticos em 8 arquivos) e **garantir consistência** (o `selector` do Deployment precisa ser igual aos labels do Pod e ao `selector` do Service; se cada um escrevesse à mão, divergiriam).

Helpers do exemplo: `name`, `fullname`, `chart`, `labels`, `selectorLabels`, `serviceAccountName`, `image`.

> Prefixe sempre o nome com o chart (`web-app.labels`): named templates são **globais** e, com subcharts, nomes iguais colidem.

# 7. NOTES.txt

Template de texto exibido ao fim de `install`/`upgrade` (e em `helm status`). Use para mostrar **como acessar** a aplicação, próximos passos e avisos.

# 8. templates/tests/

Manifestos com a annotation `helm.sh/hook: test` só são criados por `helm test <release>`. Servem como **smoke test pós-deploy** (no exemplo, um Pod `busybox` faz `wget` no Service):

```bash
helm test web-app -n dev
```

# 9. charts/ e Chart.lock

Dependências (subcharts) declaradas em `Chart.yaml`:

```yaml
dependencies:
  - name: redis
    version: "19.x.x"
    repository: https://charts.bitnami.com/bitnami
    condition: redis.enabled
```

`helm dependency update` baixa os pacotes para `charts/` e grava `Chart.lock` (versões exatas). Detalhes em [07](07-dependencias-repositorios-e-oci.md).

# 10. crds/

CustomResourceDefinitions colocadas aqui são instaladas **antes** dos templates, mas com limitações importantes: **não são atualizadas** em `helm upgrade` e **não são removidas** em `helm uninstall`. Esse é o motivo de o KEDA e o cert-manager pedirem para instalar CRDs separadamente ou via flag específica.

# 11. .helmignore

Sintaxe igual ao `.gitignore`. Exclui arquivos do `helm package`. Ex.: `.git/`, editores, testes locais.

# 12. Como os arquivos viram objetos no cluster

Exemplo real: `helm template web-app web-app -f envs/values-prod.yaml` (resumido):

```mermaid
flowchart LR
    subgraph CHART["Chart web-app"]
        V["values.yaml<br/>+ values-prod.yaml"]
        T1["templates/deployment.yaml"]
        T2["templates/service.yaml"]
        T3["templates/ingress.yaml"]
        T4["templates/hpa.yaml"]
        T5["templates/pdb.yaml"]
        T6["templates/configmap.yaml"]
        T7["templates/serviceaccount.yaml"]
    end
    subgraph CLUSTER["Objetos criados (namespace prod)"]
        D["Deployment web-app"]
        S["Service web-app"]
        I["Ingress web-app"]
        H["HPA web-app"]
        P["PDB web-app"]
        C["ConfigMap web-app"]
        SA["ServiceAccount web-app"]
        RS["ReplicaSet → Pods"]
        REL["Secret sh.helm.release.v1.web-app.v1"]
    end
    V --> T1 & T2 & T3 & T4 & T5 & T6 & T7
    T1 --> D --> RS
    T2 --> S
    T3 --> I
    T4 --> H -- "controla replicas" --> D
    T5 --> P -- "protege" --> RS
    T6 --> C -- "envFrom" --> RS
    T7 --> SA -- "serviceAccountName" --> RS
    I -- "backend" --> S -- "selector (labels)" --> RS
```

Os vínculos entre objetos (Ingress→Service→Pods, HPA→Deployment) funcionam porque os **helpers geram nomes e labels consistentes** em todos os arquivos.

# 13. Criando um chart do zero

```bash
helm create meu-chart       # gera um esqueleto completo (deployment, service, ingress, hpa, tests…)
helm lint meu-chart         # valida
helm template meu-chart ./meu-chart   # mostra o YAML que seria aplicado
```

O chart de exemplo deste módulo parte desse esqueleto (`helm create`) com hardening de segurança, ConfigMap com checksum, PDB, schema e KEDA adicionados.

Próximo: [03 — Templates e values](03-templates-e-values.md)
