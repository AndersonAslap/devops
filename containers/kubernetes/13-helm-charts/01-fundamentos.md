# 01 — Fundamentos do Helm

## Índice

1. [O problema que o Helm resolve](#1-o-problema-que-o-helm-resolve)
2. [O que é o Helm](#2-o-que-é-o-helm)
3. [Conceitos-chave](#3-conceitos-chave)
4. [Arquitetura (Helm 3)](#4-arquitetura-helm-3)
5. [Como o Helm conversa com o Kubernetes](#5-como-o-helm-conversa-com-o-kubernetes)
6. [Onde fica o estado de um release](#6-onde-fica-o-estado-de-um-release)
7. [Helm vs. Kustomize vs. YAML puro](#7-helm-vs-kustomize-vs-yaml-puro)
8. [Instalação e primeiros comandos](#8-instalação-e-primeiros-comandos)
9. [Resumo](#9-resumo)

---

# 1. O problema que o Helm resolve

Uma aplicação real no Kubernetes raramente é um único YAML. O exemplo do módulo 03 já tem `Deployment` + `Service`; uma app de produção acrescenta `ConfigMap`, `Secret`, `Ingress`, `HPA`, `PodDisruptionBudget`, `ServiceAccount`…

Agora multiplique por **ambientes** (dev, hml, prod):

```text
Sem Helm:                                    Problemas
├── dev/   deployment.yaml service.yaml …    • Cópias quase idênticas, que divergem com o tempo
├── hml/   deployment.yaml service.yaml …    • Mudar uma coisa = editar N arquivos × M ambientes
└── prod/  deployment.yaml service.yaml …    • Sem "versão" da aplicação como um todo
                                             • Sem rollback unificado ("voltar tudo para ontem")
                                             • Difícil reaproveitar o que já existe (nginx, redis, postgres)
```

O Helm resolve isso com **empacotamento + parametrização + versionamento**:

```text
Com Helm:
web-app/                  ← 1 chart, escrito uma vez, com "buracos" parametrizados
  templates/*.yaml
  values.yaml
envs/values-dev.yaml      ← só o que DIFERE em cada ambiente
envs/values-prod.yaml
```

# 2. O que é o Helm

O Helm é o **gerenciador de pacotes do Kubernetes** (como `apt`/`yum` para Linux, `npm` para Node). Ele faz quatro coisas:

| Capacidade | Descrição |
|------------|-----------|
| **Template** | Gera os manifestos YAML a partir de templates + valores |
| **Pacote** | Agrupa todos os manifestos de uma aplicação em um **chart** versionado |
| **Release** | Instala o chart no cluster e **rastreia** essa instalação (revisões) |
| **Distribuição** | Publica/baixa charts de repositórios (HTTP ou registries OCI) |

> O Helm é um **cliente** (CLI). Não há nenhum componente do Helm rodando dentro do cluster (isso mudou no Helm 3, veja a seção 4).

# 3. Conceitos-chave

```mermaid
flowchart LR
    CH["📦 Chart<br/>(pacote: templates + values padrão)"]
    VAL["⚙️ Values<br/>(valores de um ambiente)"]
    REL["🚀 Release<br/>(instância instalada no cluster)"]
    REPO[("🗄️ Repositório / OCI<br/>(onde charts são publicados)")]

    REPO -- "helm pull / install" --> CH
    CH -- "+" --> VAL
    VAL -- "helm install / upgrade" --> REL
```

| Conceito | O que é | Analogia |
|----------|---------|----------|
| **Chart** | Pasta/pacote com templates, `values.yaml` e metadados. É a "receita". | Classe / programa instalável |
| **Values** | Parâmetros que preenchem os templates. | Argumentos / arquivo de configuração |
| **Release** | Uma **instalação nomeada** de um chart em um namespace. | Instância / processo em execução |
| **Revision** | Número sequencial de cada `install`/`upgrade`/`rollback` de um release. | Commit |
| **Repository** | Servidor HTTP com um `index.yaml` listando charts. | Registro de pacotes |
| **OCI registry** | Charts armazenados como artefatos OCI (Docker Hub, GHCR, ECR, Harbor). | Registro de imagens |

Um mesmo chart pode gerar **vários releases**:

```text
chart web-app ──┬── release "web-app"      namespace prod      (values-prod.yaml)
                ├── release "web-app"      namespace hml       (values-hml.yaml)
                └── release "web-app-pr42" namespace preview   (values-dev.yaml + --set image.tag=pr42)
```

# 4. Arquitetura (Helm 3)

No Helm 2 existia o **Tiller**, um servidor dentro do cluster com permissões amplas, que era um risco de segurança. O Helm 3 o **removeu**: o CLI fala direto com a API do Kubernetes usando o **seu kubeconfig** (e portanto as **suas permissões RBAC**).

```mermaid
flowchart LR
    subgraph LOCAL["Sua máquina / Pipeline CI"]
        CLI["helm CLI"]
        VALS["values.yaml<br/>-f envs/values-prod.yaml<br/>--set ..."]
        CHART["Chart (pasta ou .tgz)"]
        KC["kubeconfig<br/>(credenciais)"]
    end
    subgraph K8S["Cluster Kubernetes"]
        API["kube-apiserver"]
        ETCD[("etcd")]
        subgraph NS["Namespace do release"]
            OBJ["Deployment, Service,<br/>Ingress, HPA…"]
            SEC["Secret sh.helm.release.v1.NOME.vN<br/>(estado do release)"]
        end
    end
    REPO[("Repositório / OCI")]

    REPO -. "helm pull" .-> CHART
    CHART --> CLI
    VALS --> CLI
    KC --> CLI
    CLI -- "HTTPS (REST)" --> API
    API <--> ETCD
    API --> OBJ
    API --> SEC
```

Consequência prática: **quem pode rodar `helm upgrade` é quem tem permissão de criar/alterar aqueles recursos** no namespace. Em CI, use uma ServiceAccount/credencial restrita ao namespace do ambiente.

# 5. Como o Helm conversa com o Kubernetes

O ciclo de um `helm install` / `helm upgrade`:

```mermaid
sequenceDiagram
    autonumber
    actor U as Você / CI
    participant H as helm CLI
    participant API as kube-apiserver
    participant CTRL as Controllers (Deployment, RS…)

    U->>H: helm upgrade --install web-app ./web-app -f envs/values-prod.yaml
    H->>H: 1. Carrega chart + mescla values (defaults < -f < --set)
    H->>H: 2. Valida com values.schema.json
    H->>H: 3. Renderiza templates → YAML puro (local, sem rede)
    H->>API: 4. Lê o release anterior (Secret sh.helm.release.v1…)
    H->>H: 5. Calcula o diff (anterior × atual × estado real no cluster)
    H->>API: 6. Aplica create/patch/delete dos manifestos
    H->>API: 7. Grava nova revisão do release (Secret)
    opt --wait / --atomic
        H->>API: 8. Aguarda recursos ficarem Ready
    end
    API-->>CTRL: Controllers reconciliam (cria ReplicaSet, Pods…)
    H-->>U: STATUS: deployed (REVISION N)
```

**Ponto central:** o Helm é só um *gerador + aplicador* de YAML. Quem realmente cria Pods, agenda, expõe etc. continua sendo o próprio Kubernetes. Para o cluster, o resultado é o mesmo que um `kubectl apply -f`. A diferença é a camada de **template, versão e histórico** por cima.

# 6. Onde fica o estado de um release

O Helm 3 guarda cada revisão como um **Secret** no namespace do release:

```bash
kubectl get secret -n prod -l owner=helm
# NAME                          TYPE                 DATA
# sh.helm.release.v1.web-app.v1   helm.sh/release.v1   1
# sh.helm.release.v1.web-app.v2   helm.sh/release.v1   1
```

O conteúdo (comprimido em gzip + base64) inclui: o **chart**, os **values usados** e o **manifesto renderizado**. É isso que permite `helm rollback` e `helm get values`.

> ⚠️ **Segurança:** os values aplicados ficam nesse Secret. Se você passar uma senha por `--set`, ela fica armazenada ali. Quem tem acesso de leitura a Secrets do namespace consegue extraí-la. Por isso, **segredos não devem ir nos values**: veja [06-ambiente-produtivo.md](06-ambiente-produtivo.md#4-segredos).

Por padrão o Helm mantém as últimas **10** revisões (`--history-max`).

# 7. Helm vs. Kustomize vs. YAML puro

| Critério | YAML puro | Kustomize | Helm |
|----------|-----------|-----------|------|
| Curva de aprendizado | Nenhuma | Baixa | Média (templates Go) |
| Reuso entre ambientes | Cópia | Overlays/patches | Values |
| Empacotar e distribuir | Não | Não (é só uma pasta/Git) | **Sim** (charts versionados) |
| Histórico/rollback | Não | Não | **Sim** (releases) |
| Lógica (if/loop) | Não | Limitada | **Completa** |
| Instalar software de terceiros (ingress-nginx, cert-manager, KEDA) | Manual | Possível | **Padrão de mercado** |
| Legibilidade do resultado | Alta | Alta | Menor (YAML + `{{ }}`) |

Os dois podem coexistir (Argo CD aceita ambos; também dá para rodar Kustomize sobre a saída de `helm template`). Regra prática:

- **Instalar ferramentas de terceiros** → Helm (quase sempre é a forma oficial).
- **Sua própria aplicação, muitos ambientes, quer distribuir/versionar** → Helm.
- **Sua aplicação, poucos ambientes, só ajustes pontuais** → Kustomize já basta.

# 8. Instalação e primeiros comandos

```bash
# Instalação (script oficial)
curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
helm version

# Repositório público de exemplo
helm repo add bitnami https://charts.bitnami.com/bitnami
helm repo update
helm search repo nginx                 # procurar charts

# Instalar um chart de terceiros
helm install meu-nginx bitnami/nginx -n estudo --create-namespace
helm list -n estudo                    # releases do namespace
helm status meu-nginx -n estudo
helm uninstall meu-nginx -n estudo
```

Autocompletar no bash: `source <(helm completion bash)`.

# 9. Resumo

- Helm = **template + pacote + release + distribuição** para Kubernetes.
- **Chart** (receita) + **Values** (parâmetros) → **Release** (instância com histórico de **revisões**).
- Helm 3 não tem Tiller: é um CLI que usa o **seu kubeconfig/RBAC**.
- O estado do release fica em **Secrets** `sh.helm.release.v1.<nome>.v<N>` no namespace; os values ficam armazenados ali, então **não coloque segredos em values**.
- Para o cluster, o resultado é igual a `kubectl apply`; o Helm adiciona template, versão, histórico e rollback.

Próximo: [02 — Anatomia do chart](02-anatomia-do-chart.md)
