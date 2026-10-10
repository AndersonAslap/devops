# 001 — Onde as imagens ficam salvas no Kubernetes?

> **Módulo de origem:** [03-recursos-de-deploy-no-k8s](../03-recursos-de-deploy-no-k8s)
> **Tags:** imagem, registry, containerd, kubelet, imagePullPolicy, imagePullSecrets

## Índice

1. [Pergunta](#1-pergunta)
2. [Resposta curta](#2-resposta-curta)
3. [Visão geral da arquitetura](#3-visão-geral-da-arquitetura)
4. [Os três lugares onde uma imagem existe](#4-os-três-lugares-onde-uma-imagem-existe)
5. [O que o Kubernetes guarda (e o que não guarda)](#5-o-que-o-kubernetes-guarda-e-o-que-não-guarda)
6. [Fluxo completo: do `kubectl apply` ao container rodando](#6-fluxo-completo-do-kubectl-apply-ao-container-rodando)
7. [Dentro do Node: como a imagem é armazenada](#7-dentro-do-node-como-a-imagem-é-armazenada)
8. [Quando o Node baixa a imagem: `imagePullPolicy`](#8-quando-o-node-baixa-a-imagem-imagepullpolicy)
9. [Registry privado: `imagePullSecrets`](#9-registry-privado-imagepullsecrets)
10. [Limpeza: o que acontece quando o disco enche](#10-limpeza-o-que-acontece-quando-o-disco-enche)
11. [Clusters locais (minikube, kind, Docker Desktop)](#11-clusters-locais-minikube-kind-docker-desktop)
12. [Exemplo do seu `deployment.yml`](#12-exemplo-do-seu-deploymentyml)
13. [Na prática: comandos para ver tudo isso](#13-na-prática-comandos-para-ver-tudo-isso)
14. [Armadilhas comuns](#14-armadilhas-comuns)
15. [Resumo](#15-resumo)

---

# 1. Pergunta

> No Kubernetes, onde as imagens ficam salvas?

# 2. Resposta curta

O Kubernetes **não armazena imagens**. Ele só guarda, no campo `image:` do manifesto, o **nome** da imagem (uma referência de texto).

A imagem de verdade vive em **dois lugares**:

1. **Registry** (Docker Hub, GHCR, ECR, GCR, Harbor…): o repositório central, de onde a imagem é baixada.
2. **Disco de cada Node**: uma cópia em cache, gerenciada pelo *container runtime* (normalmente o **containerd**), criada quando o Pod é agendado naquele Node.

> Analogia: o Kubernetes é como um gerente de loja que anota *"preciso do produto X"* (nome da imagem). O produto fica no **depósito** (registry). Cada **filial** (Node) guarda uma cópia em sua prateleira (cache local) para não precisar buscar de novo.

---

# 3. Visão geral da arquitetura

```mermaid
flowchart TB
    DEV["👨‍💻 Você<br/>docker build + docker push"]

    subgraph REG["☁️ REGISTRY (armazenamento definitivo)"]
        direction TB
        R1["Docker Hub<br/>kubedevio/web-color:latest"]
        R2["GHCR / ECR / GCR / Harbor<br/>(registry privado)"]
    end

    subgraph CLUSTER["⎈ CLUSTER KUBERNETES"]
        direction TB

        subgraph CP["Control Plane"]
            API["kube-apiserver"]
            ETCD[("etcd<br/>guarda só o NOME da imagem<br/>dentro do manifesto")]
            SCH["kube-scheduler"]
            API <--> ETCD
            API <--> SCH
        end

        subgraph N1["Node 1"]
            K1["kubelet"]
            subgraph RT1["Container Runtime (containerd)"]
                C1[("💾 Cache local de imagens<br/>/var/lib/containerd")]
            end
            P1["Pod → containers"]
            K1 -- "CRI" --> RT1
            RT1 --> P1
        end

        subgraph N2["Node 2"]
            K2["kubelet"]
            subgraph RT2["Container Runtime (containerd)"]
                C2[("💾 Cache local de imagens<br/>/var/lib/containerd")]
            end
            P2["Pod → containers"]
            K2 -- "CRI" --> RT2
            RT2 --> P2
        end

        API -- "Pod atribuído ao Node" --> K1
        API -- "Pod atribuído ao Node" --> K2
    end

    DEV -- "① push" --> REG
    RT1 -- "② pull (camadas)" --> REG
    RT2 -- "② pull (camadas)" --> REG

    style REG fill:#fff3cd,stroke:#b8860b,stroke-width:2px
    style CLUSTER fill:#e8f1ff,stroke:#326ce5,stroke-width:2px
    style CP fill:#d6e4ff,stroke:#326ce5
    style ETCD fill:#ffffff,stroke:#326ce5
    style C1 fill:#d4edda,stroke:#28a745,stroke-width:2px
    style C2 fill:#d4edda,stroke:#28a745,stroke-width:2px
```

Versão em ASCII (para ler no terminal):

```text
                     ┌───────────────────────────────────────────────┐
  docker build       │  REGISTRY  (Docker Hub / GHCR / ECR / Harbor)  │
  docker push ─────► │  ★ armazenamento DEFINITIVO das imagens ★      │
                     │  kubedevio/web-color:latest                    │
                     └──────────────▲──────────────────▲──────────────┘
                                    │ pull             │ pull
        ┌───────────────────────────┼──────────────────┼──────────────┐
        │  CLUSTER KUBERNETES       │                  │              │
        │                           │                  │              │
        │  ┌─ Control Plane ────────┼──────────────────┼───────────┐  │
        │  │  kube-apiserver ◄──► etcd                              │  │
        │  │       │              (só guarda o NOME da imagem)      │  │
        │  │       └──► kube-scheduler (escolhe o Node)             │  │
        │  └──────────────┬──────────────────┬──────────────────────┘  │
        │                 │ "rode este Pod"  │                         │
        │  ┌─ Node 1 ─────▼──────┐  ┌─ Node 2 ▼───────────────────┐   │
        │  │ kubelet             │  │ kubelet                      │   │
        │  │   │ CRI             │  │   │ CRI                      │   │
        │  │ containerd ─────────┼──┘ containerd ─────────────────┼───┘
        │  │   │                 │  │   │                          │
        │  │ ┌─▼───────────────┐ │  │ ┌─▼────────────────┐         │
        │  │ │ 💾 CACHE LOCAL  │ │  │ │ 💾 CACHE LOCAL   │         │
        │  │ │ /var/lib/       │ │  │ │ /var/lib/        │         │
        │  │ │  containerd     │ │  │ │  containerd      │         │
        │  │ └─────────────────┘ │  │ └──────────────────┘         │
        │  │ Pod → containers    │  │ Pod → containers             │
        │  └─────────────────────┘  └──────────────────────────────┘
        └───────────────────────────────────────────────────────────┘
```

---

# 4. Os três lugares onde uma imagem existe

| # | Onde | O que guarda | Quem gerencia | Duração |
|---|------|--------------|---------------|---------|
| 1 | **Registry** (Docker Hub, GHCR, ECR…) | A imagem **completa** (manifest + camadas) | Você / o provedor | Permanente |
| 2 | **Cache do Node** (`/var/lib/containerd`) | **Cópia** das camadas que o Node já baixou | containerd + kubelet (limpeza automática) | Até a limpeza (GC) |
| 3 | **etcd** (via API Server) | Apenas o **texto** `image: kubedevio/web-color:latest` dentro do Pod/Deployment | Control Plane | Enquanto o objeto existir |

Ou seja: **só o registry é a "fonte da verdade"**. O cache do Node é descartável e reconstruível, e o etcd só guarda uma referência.

---

# 5. O que o Kubernetes guarda (e o que não guarda)

```mermaid
flowchart LR
    subgraph K8S["O que o Kubernetes guarda ✅"]
        A["Nome da imagem<br/><code>kubedevio/web-color:latest</code>"]
        B["imagePullPolicy"]
        C["imagePullSecrets<br/>(referência à credencial)"]
    end
    subgraph NOT["O que o Kubernetes NÃO guarda ❌"]
        D["Camadas (layers) da imagem"]
        E["Binários / arquivos da aplicação"]
        F["Histórico de versões da imagem"]
    end
    K8S -. "apenas aponta para" .-> REG[("Registry")]
    NOT -. "ficam no" .-> REG
    NOT -. "e em cache no" .-> NODE[("Disco do Node")]

    style K8S fill:#d4edda,stroke:#28a745
    style NOT fill:#f8d7da,stroke:#dc3545
```

Por isso você consegue **apagar o cluster inteiro e recriar**: as imagens continuam seguras no registry.

---

# 6. Fluxo completo: do `kubectl apply` ao container rodando

```mermaid
sequenceDiagram
    autonumber
    actor U as Você
    participant API as kube-apiserver
    participant E as etcd
    participant S as kube-scheduler
    participant K as kubelet (Node)
    participant RT as containerd (Node)
    participant REG as Registry

    U->>API: kubectl apply -f deployment.yml
    API->>E: Salva o Deployment (com image: "kubedevio/web-color:latest")
    Note over API,E: Só o NOME da imagem é gravado
    API->>API: Deployment → ReplicaSet → Pod (sem Node ainda)
    S->>API: Observa Pod pendente
    S->>API: Define o Node (spec.nodeName = node-1)
    K->>API: Observa Pod atribuído ao meu Node
    K->>RT: CRI: a imagem já existe localmente?
    alt Imagem NÃO está no cache (ou policy = Always)
        RT->>REG: Autentica (se privado) e pede o manifest
        REG-->>RT: Manifest (lista de camadas, digest)
        loop Para cada camada que falta
            RT->>REG: GET blob (camada)
            REG-->>RT: Camada (.tar.gz)
        end
        RT->>RT: Descompacta e guarda em /var/lib/containerd
    else Imagem JÁ está no cache (IfNotPresent)
        RT-->>K: Usa a cópia local (sem rede)
    end
    K->>RT: Cria e inicia o container
    K->>API: Status do Pod: Running
```

Em palavras:

1. Você aplica o manifesto. O **API Server** grava no **etcd** só o texto do nome da imagem.
2. O **Scheduler** escolhe em qual Node o Pod vai rodar (não olha a imagem em si, a não ser por afinidade/recursos).
3. O **kubelet** do Node escolhido vê o Pod novo e pede ao **containerd** (via CRI) para rodar.
4. O **containerd** verifica o cache local. Se faltar (ou se a policy mandar), baixa do **registry**, camada por camada.
5. Com a imagem local, o container é criado e iniciado.

Cada Node baixa **por conta própria**. Se você tem 3 Nodes e o Pod é agendado nos 3, serão **3 downloads independentes** (um por Node).

---

# 7. Dentro do Node: como a imagem é armazenada

Uma imagem é um conjunto de **camadas (layers) imutáveis**, identificadas por hash (digest `sha256:...`). O containerd guarda isso em duas áreas:

```mermaid
flowchart TB
    subgraph NODE["💻 Node (Linux)"]
        subgraph CD["containerd — /var/lib/containerd"]
            direction TB
            CS["<b>Content Store</b><br/>io.containerd.content.v1.content<br/>blobs compactados (.tar.gz) por digest<br/>+ manifests e configs"]
            SN["<b>Snapshotter (overlayfs)</b><br/>io.containerd.snapshotter.v1.overlayfs<br/>camadas já descompactadas, prontas para montar"]
            MD[("Metadata DB<br/>nome → digest")]
            CS --> SN
            MD -. "índice" .-> CS
        end
        subgraph CTR["Container em execução"]
            direction TB
            RO["Camadas da imagem (somente leitura)"]
            RW["Camada de escrita do container (efêmera)"]
            RO --> RW
        end
        SN -- "overlay mount" --> CTR
    end

    style CS fill:#fff3cd,stroke:#b8860b
    style SN fill:#d4edda,stroke:#28a745
    style RW fill:#f8d7da,stroke:#dc3545
```

```text
Node
└── /var/lib/containerd/
    ├── io.containerd.content.v1.content/     ← blobs baixados do registry (por sha256)
    ├── io.containerd.snapshotter.v1.overlayfs/ ← camadas descompactadas (usadas no container)
    └── io.containerd.metadata.v1.bolt/       ← banco: "nome da imagem" → digest
```

Pontos importantes:

- **Camadas são compartilhadas**: se duas imagens usam a mesma camada base (ex.: `alpine`), ela é baixada e armazenada **uma única vez** no Node.
- **A camada de escrita do container é efêmera**: arquivos criados dentro do container somem quando ele é recriado (por isso existem Volumes, assunto do módulo 06).
- Com **Docker Engine** (clusters antigos, antes do Kubernetes 1.24 removeu o dockershim) o caminho era `/var/lib/docker`. Hoje o padrão é **containerd** (ou **CRI-O**, que usa `/var/lib/containers`).

---

# 8. Quando o Node baixa a imagem: `imagePullPolicy`

O campo `imagePullPolicy` decide se o kubelet consulta o registry ou usa o cache.

| Policy | Comportamento |
|--------|---------------|
| `Always` | **Sempre** consulta o registry. Compara o digest; só baixa as camadas se mudou. |
| `IfNotPresent` | Só baixa se a imagem **não existir** no cache do Node. |
| `Never` | **Nunca** baixa. Se não estiver no Node, o Pod falha (`ErrImageNeverPull`). |

**Valor padrão quando você não escreve nada:**

| Tag da imagem | Policy padrão |
|---------------|---------------|
| `:latest` ou **sem tag** | `Always` |
| Qualquer outra tag (`:1.2.3`) | `IfNotPresent` |
| Digest (`@sha256:...`) | `IfNotPresent` |

```mermaid
flowchart TD
    START(["Pod agendado no Node"]) --> POL{"imagePullPolicy?"}
    POL -- "Always" --> CHK["Consulta o registry<br/>(compara digest)"]
    POL -- "IfNotPresent" --> LOC{"Imagem já está<br/>no cache do Node?"}
    POL -- "Never" --> LOC2{"Imagem já está<br/>no cache do Node?"}

    CHK --> CHG{"Digest mudou<br/>ou camada falta?"}
    CHG -- "Sim" --> PULL["Baixa camadas faltantes"]
    CHG -- "Não" --> USE["Usa cache local"]

    LOC -- "Não" --> PULL
    LOC -- "Sim" --> USE
    LOC2 -- "Sim" --> USE
    LOC2 -- "Não" --> ERR["❌ ErrImageNeverPull"]

    PULL -- "falhou" --> BO["❌ ErrImagePull → ImagePullBackOff"]
    PULL -- "ok" --> RUN
    USE --> RUN(["✅ Container inicia"])

    style ERR fill:#f8d7da,stroke:#dc3545
    style BO fill:#f8d7da,stroke:#dc3545
    style RUN fill:#d4edda,stroke:#28a745
```

> **Boa prática:** use tags **imutáveis e específicas** (`:1.4.2`, ou o hash do commit) em produção. `:latest` é ambíguo: cada Node pode acabar com uma versão diferente, e fica impossível saber o que está rodando.

---

# 9. Registry privado: `imagePullSecrets`

Se a imagem está em um registry privado, o kubelet precisa de **credenciais**. Elas ficam em um **Secret** do tipo `docker-registry`, referenciado no Pod.

```mermaid
flowchart LR
    SEC["🔐 Secret<br/>type: kubernetes.io/dockerconfigjson<br/>(usuário + token do registry)"]
    POD["Pod<br/>spec.imagePullSecrets:<br/>- name: regcred"]
    K["kubelet"]
    REG[("Registry privado")]

    POD -- "referencia" --> SEC
    K -- "lê o Secret" --> SEC
    K -- "usa credencial no pull" --> REG
```

```bash
kubectl create secret docker-registry regcred \
  --docker-server=ghcr.io \
  --docker-username=<usuario> \
  --docker-password=<token>
```

```yaml
spec:
  imagePullSecrets:
    - name: regcred
  containers:
    - name: app
      image: ghcr.io/minha-org/minha-app:1.0.0
```

O tema é aprofundado no módulo [04-repositorios-privados](../04-repositorios-privados).

---

# 10. Limpeza: o que acontece quando o disco enche

Como o cache fica no disco do Node, o **kubelet faz garbage collection** de imagens **não utilizadas por nenhum container**:

```mermaid
flowchart LR
    A["Uso do disco das imagens"] --> B{"≥ 85%<br/>(imageGCHighThresholdPercent)"}
    B -- "Não" --> OK["Nada a fazer"]
    B -- "Sim" --> C["Remove imagens sem uso,<br/>as mais antigas primeiro"]
    C --> D{"Chegou a ≤ 80%<br/>(imageGCLowThresholdPercent)?"}
    D -- "Não" --> C
    D -- "Sim" --> OK
```

- Imagens **em uso** por algum container **nunca** são removidas.
- Após remover, se um Pod precisar da imagem de novo, ela será **baixada outra vez** do registry (por isso o registry é a fonte da verdade).
- Valores padrão: alta 85%, baixa 80% (configuráveis no kubelet).

---

# 11. Clusters locais (minikube, kind, Docker Desktop)

Em ambiente de estudo, o "Node" é uma VM ou um container, e a imagem precisa estar **dentro dele**, não só no seu Docker local.

```mermaid
flowchart LR
    subgraph HOST["Sua máquina (WSL2 / Linux)"]
        D["Docker local<br/>docker images"]
        subgraph NODEC["Node do cluster (VM/container)"]
            RT["containerd<br/>do Node"]
        end
    end
    D -. "❌ NÃO é visto automaticamente" .-> RT
    D -- "minikube image load<br/>kind load docker-image" --> RT
    REG[("Docker Hub")] -- "pull normal" --> RT
```

| Ferramenta | Como levar uma imagem local para o cluster |
|------------|--------------------------------------------|
| **minikube** | `minikube image load minha-app:1.0` ou `eval $(minikube docker-env)` e depois `docker build` |
| **kind** | `kind load docker-image minha-app:1.0` |
| **Docker Desktop (K8s)** | Usa o mesmo Docker do host, então a imagem local já aparece (com `imagePullPolicy: IfNotPresent` ou `Never`) |

Armadilha comum: você faz `docker build -t minha-app:latest .` e o Pod dá `ErrImagePull`. Causa: a tag `:latest` usa policy `Always` e a imagem só existe localmente, não no registry.

---

# 12. Exemplo do seu `deployment.yml`

Arquivo: [`../03-recursos-de-deploy-no-k8s/k8s/deployment.yml`](../03-recursos-de-deploy-no-k8s/k8s/deployment.yml)

```yaml
containers:
  - name: web
    image: kubedevio/web-color:latest
```

Lendo a referência da imagem:

```text
  kubedevio / web-color : latest
  └───┬────┘   └───┬───┘   └──┬──┘
   usuário/org  repositório   tag
  (registry omitido → Docker Hub: docker.io/kubedevio/web-color:latest)
```

O que acontece com ele:

1. Sem registry no nome → o runtime assume **Docker Hub** (`docker.io`).
2. Tag `:latest` → policy padrão **`Always`**.
3. Todo Pod novo faz o kubelet consultar o Docker Hub, comparar o digest e baixar só o que mudou.
4. A imagem fica em cache em `/var/lib/containerd` do Node onde o Pod rodar.
5. Com `replicas: 1`, só **um Node** baixa. Com `replicas: 3` espalhadas em 3 Nodes, **cada Node baixa a sua cópia**.

---

# 13. Na prática: comandos para ver tudo isso

**Qual imagem e qual policy um Pod usa:**

```bash
kubectl get pod <pod> -o jsonpath='{.spec.containers[*].image}{"\n"}'
kubectl get pod <pod> -o jsonpath='{.spec.containers[*].imagePullPolicy}{"\n"}'
```

**Digest exato que está rodando (a "identidade" real da imagem):**

```bash
kubectl get pod <pod> -o jsonpath='{.status.containerStatuses[*].imageID}{"\n"}'
```

**Eventos do pull (Pulling, Pulled, Failed, BackOff):**

```bash
kubectl describe pod <pod>      # veja a seção Events
kubectl get events --sort-by=.lastTimestamp
```

**Em qual Node o Pod está (e portanto, onde está o cache):**

```bash
kubectl get pod <pod> -o wide
```

**Listar as imagens em cache dentro do Node:**

```bash
# Num Node com containerd (precisa acessar o Node; no minikube: minikube ssh)
sudo crictl images
sudo crictl rmi <imagem>        # remove do cache do Node

# Imagens que cada Node reporta, sem entrar nele:
kubectl get node <node> -o jsonpath='{range .status.images[*]}{.names[1]}{"\t"}{.sizeBytes}{"\n"}{end}'
```

**Ver o espaço usado:**

```bash
sudo du -sh /var/lib/containerd
```

---

# 14. Armadilhas comuns

| Sintoma | Causa provável | Como resolver |
|---------|----------------|---------------|
| `ErrImagePull` → `ImagePullBackOff` | Nome/tag errado, imagem não existe, ou sem credencial | `kubectl describe pod` e confira o evento; valide com `docker pull` |
| `ImagePullBackOff` em registry privado | Falta `imagePullSecrets` ou o token expirou | Crie/atualize o Secret `docker-registry` |
| Pod usa versão **antiga** da imagem | Tag mutável (`:latest`) com `IfNotPresent`, ou Node com cache velho | Use tag imutável e/ou `imagePullPolicy: Always` |
| Funciona local, falha no cluster | Imagem só existe no seu Docker, não no registry | `docker push` ou `minikube image load` / `kind load` |
| `ErrImageNeverPull` | `imagePullPolicy: Never` sem a imagem no Node | Carregue a imagem no Node ou mude a policy |
| Pull muito lento / rate limit do Docker Hub | Muitos Nodes baixando da internet | Autentique no Docker Hub, use registry espelho/privado |
| Disco do Node cheio | Muitas imagens em cache | Ajuste o GC do kubelet, `crictl rmi`, imagens menores |

---

# 15. Resumo

- **Kubernetes não guarda imagens.** Ele guarda só o **nome** (no etcd, dentro do manifesto).
- **Fonte da verdade:** o **registry** (Docker Hub, GHCR, ECR, Harbor…).
- **Cache:** cada **Node** mantém suas próprias cópias em `/var/lib/containerd`, gerenciadas pelo **containerd**.
- Quem baixa é o **containerd do Node**, comandado pelo **kubelet**; o Control Plane não participa do download.
- `imagePullPolicy` decide se consulta o registry: padrão `Always` para `:latest`, `IfNotPresent` para o resto.
- Registry privado exige `imagePullSecrets`.
- O kubelet faz **GC** das imagens sem uso quando o disco passa de 85%.
- Em cluster local, a imagem precisa ser **enviada ao Node** (`minikube image load`, `kind load docker-image`) ou estar num registry.
- Em produção: **tags imutáveis** (versão ou digest), nunca `:latest`.

## Veja também

- [`../01-primeiros-passos/resumo.md`](../01-primeiros-passos/resumo.md): Pod, ReplicaSet e Deployment
- [`../comandos.md`](../comandos.md): cola de comandos (seção de `ImagePullBackOff` e `docker-registry`)
- [`../04-repositorios-privados`](../04-repositorios-privados): aprofundamento em registry privado
- [`../06-persistencia-de-dados-e-volume`](../06-persistencia-de-dados-e-volume): onde guardar dados que não podem sumir com o container
