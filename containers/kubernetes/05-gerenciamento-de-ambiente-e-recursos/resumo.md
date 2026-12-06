# **Namespaces**

### O que é

- O namespace do Kubernetes lembra o conceito de namespace do kernel do Linux (isolar processos), mas tem uma abrangência maior.
- No Kubernetes, ele cria **clusters lógicos dentro do cluster físico**. Não são clusters separados: as máquinas (nós) são as mesmas, mas é como se existissem vários clusters dentro do principal.
- Dentro de cada namespace ficam agrupados Pods, Deployments, Services e os demais objetos.

### Por que usar

Em um cluster real rodam muitas coisas ao mesmo tempo, com ambientes e versões diferentes. Exemplo de um e-commerce: carrinho de compras em homologação e em produção, serviço de listagem de produtos etc., usados por equipes diferentes. Conforme a complexidade cresce, fica difícil gerenciar tudo misturado.

O namespace ajuda a:

- **Agrupar e organizar** os objetos.
- **Isolar** os recursos entre ambientes, projetos ou times.
- **Controlar o acesso**, dando a cada usuário a permissão correta só no namespace dele (RBAC).
- **Separar os recursos computacionais**, limitando CPU e memória por namespace (ResourceQuota e LimitRange).

### Quando usar (como dividir)

Depende das regras e do processo da empresa. As divisões mais comuns são:

- Por **ambiente**: `producao`, `homologacao`, `desenvolvimento`.
- Por **projeto ou aplicação**: `kubnews`, `listagem-produtos`.
- Por **squad ou time**.

### Namespaces que já existem no cluster

Liste com `kubectl get namespace` (ou `kubectl get ns`).

| Namespace | Para que serve |
|---|---|
| **default** | Namespace padrão. Todo objeto criado **sem namespace especificado** vai para ele. |
| **kube-system** | Objetos criados pelo próprio Kubernetes, ligados ao gerenciamento do cluster (CoreDNS, Metrics Server, Traefik etc.). Só se mexe nele para manutenção do cluster. |
| **kube-public** | Objetos de **acesso público**. É pouco utilizado. |
| **kube-node-lease** | Usado pelo kubelet para guardar e enviar ao control plane as informações de "vida" (heartbeat) dos nós e containers. Você normalmente não usa. |

> **Boa prática**: não use o `default`. Crie um namespace para cada aplicação ou ambiente (ex.: `kubnews`, `kubnews-prod`) e coloque os objetos nele.

Para ver os objetos de um namespace específico use `-n`:

```bash
kubectl get all -n kube-system
```

---

## **Criação de namespace**

### Pelo comando (imperativo)

```bash
kubectl create namespace kubnews
kubectl get namespace
kubectl delete namespace kubnews
```

### Por manifesto (declarativo, recomendado)

Guarda a definição no repositório e permite versionar.

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: kubnews
  labels:
    env: producao
```

```bash
kubectl apply -f namespace.yml
```

> **Atenção**: ao apagar um namespace, **todos os objetos dentro dele são apagados junto**.

---

## **Criação de objetos em um namespace**

Há três formas de dizer em qual namespace o objeto vai ser criado.

**1. Na linha de comando, com `-n`:**

```bash
kubectl apply -f deployment.yml -n kubnews
kubectl get pods -n kubnews
```

**2. No manifesto, em `metadata.namespace` (recomendado, pois o arquivo já carrega o destino):**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: kubnews
  namespace: kubnews
spec:
  # ...
```

**3. Mudando o namespace padrão do contexto atual**, para não precisar repetir o `-n`:

```bash
kubectl config set-context --current --namespace=kubnews
```

Outros comandos úteis:

```bash
kubectl get pods -A                 # lista de todos os namespaces (--all-namespaces)
kubectl get all -n kubnews          # tudo de um namespace
kubectl delete -f deployment.yml -n kubnews
```

> Se não informar nada, o objeto vai para o `default`. Se o manifesto tem `namespace` e você passa um `-n` diferente, o kubectl acusa conflito.

---

## **Comunicação entre namespaces (DNS)**

Os namespaces isolam **organização e permissões**, mas **não isolam a rede por padrão**: um Pod de um namespace consegue falar com Pods e Services de outro. O que muda é como se **resolve o nome** do Service, pelo DNS interno do cluster (CoreDNS).

Formato completo do nome de um Service:

```
<nome-do-service>.<namespace>.svc.cluster.local
```

| Situação | Como chamar |
|---|---|
| **Mesmo namespace** | só o nome: `api` |
| **Outro namespace** | `api.producao` ou `api.producao.svc.cluster.local` |

Exemplo: um Pod no namespace `frontend` chamando o Service `api` do namespace `backend`:

```bash
curl http://api.backend:3000
# ou, o nome completo (FQDN)
curl http://api.backend.svc.cluster.local:3000
```

Pontos importantes:

- Usar apenas `api` de dentro de outro namespace **não funciona**, pois o nome é resolvido no namespace do próprio Pod.
- Se precisar **bloquear** a comunicação entre namespaces, use **NetworkPolicy** (precisa de um plugin de rede que a suporte).

### Service do tipo ExternalName

- **O que é**: um Service que **não tem selector nem Pods por trás**. Ele funciona como um **apelido DNS** (registro `CNAME`): quando alguém consulta o nome do Service, o DNS do cluster responde com outro nome de host, sem fazer proxy nem balanceamento.
- **Quando usar**:
  - Para dar um **nome curto e fixo a um Service de outro namespace**, para a aplicação chamar só `api` em vez de `api.backend.svc.cluster.local`.
  - Para apontar para um **serviço externo ao cluster** (banco gerenciado na nuvem, API de terceiros), de modo que a aplicação use sempre o mesmo nome interno. Se o endereço externo mudar, você altera só o Service, sem mexer na aplicação nem no código.
  - Para **migrar aos poucos** uma dependência de dentro para fora do cluster (ou o contrário), trocando só o Service.
- **Como usar**:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: api
  namespace: frontend
spec:
  type: ExternalName
  externalName: api.backend.svc.cluster.local
```

Agora, um Pod do namespace `frontend` pode chamar apenas `http://api:3000`. O DNS devolve `api.backend.svc.cluster.local`, que é o Service real do namespace `backend`.

Exemplo apontando para fora do cluster:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: banco
spec:
  type: ExternalName
  externalName: meu-banco.abc123.us-east-1.rds.amazonaws.com
```

- **Limitações**:
  - Não define `ports` nem `selector`, e não faz balanceamento: só devolve o nome.
  - O `externalName` deve ser um **nome DNS**, não um IP.
  - Por ser um CNAME, quem chama usa a **porta real** do destino.
  - Com HTTP/HTTPS, o cabeçalho `Host` e o certificado TLS podem não bater com o nome original, pois o cliente chama `api` e o destino espera outro nome.

---

## **Objetos namespaced (e os que não são)**

Nem todo objeto pertence a um namespace.

- **Namespaced**: ficam dentro de um namespace. Exemplos: Pod, Deployment, ReplicaSet, Service, ConfigMap, Secret, Ingress, PersistentVolumeClaim, Role, RoleBinding.
- **Não namespaced** (do cluster inteiro): Node, Namespace, PersistentVolume, StorageClass, ClusterRole, ClusterRoleBinding.

Para conferir o que é de cada tipo:

```bash
kubectl api-resources --namespaced=true    # objetos que ficam em namespace
kubectl api-resources --namespaced=false   # objetos do cluster inteiro
```

Para saber isso na prática: se o objeto é namespaced, `kubectl get <objeto>` mostra apenas os do namespace atual (ou do `default`), e é preciso usar `-n` ou `-A` para ver os demais.

---

# **Múltiplos Clusters**

## **Resumo da aula**

- Em ambientes mais complexos (alta disponibilidade, microsserviços) é comum ter **mais de um cluster**: homologação, produção, teste, ou um cluster por setor/squad.
- O `kubectl` acessa cada cluster pelo **kubeconfig**, um arquivo YAML que fica por padrão em `~/.kube/config`.
- O arquivo tem quatro partes:
  - **clusters**: nome, certificado de autoridade (CA) e endereço do API Server.
  - **users**: nome do usuário e credencial (token ou certificado).
  - **contexts**: a **combinação de um cluster com um usuário**, com um nome.
  - **current-context**: o contexto em uso agora, onde os comandos do `kubectl` são aplicados.
- Para vários clusters, o arquivo passa a ter várias entradas de cluster, usuário e contexto, e o `current-context` define qual está ativo.
- A aula usou dois kubeconfigs (produção e homologação). Os próximos vídeos mostram como separar, combinar e trocar de contexto.

## **Estrutura do kubeconfig**

```yaml
apiVersion: v1
kind: Config
clusters:
  - name: cluster-prod
    cluster:
      server: https://prod.exemplo.com:6443
      certificate-authority-data: <base64>
  - name: cluster-hml
    cluster:
      server: https://hml.exemplo.com:6443
      certificate-authority-data: <base64>
users:
  - name: admin-prod
    user:
      token: <token>
  - name: admin-hml
    user:
      token: <token>
contexts:
  - name: prod
    context:
      cluster: cluster-prod
      user: admin-prod
      namespace: kubnews      # opcional
  - name: hml
    context:
      cluster: cluster-hml
      user: admin-hml
current-context: hml
```

## **Como trabalhar com vários clusters (on-premise ou multi-cloud)**

O princípio é o mesmo em qualquer lugar: **cada cluster vira uma entrada no kubeconfig**, não importa se roda on-premise, na AWS, no Azure ou no Google Cloud.

- **On-premise** (kubeadm, K3s, Rancher etc.): copie o kubeconfig gerado no servidor (no K3s, `/etc/rancher/k3s/k3s.yaml`) e ajuste o `server` para o IP/DNS acessível.
- **Clusters locais** (Kind, K3D, minikube): já adicionam o contexto sozinhos ao `~/.kube/config` ao criar o cluster.
- **Nuvem**: o provedor tem um comando que baixa as credenciais e já mescla no kubeconfig:

```bash
aws eks update-kubeconfig --name meu-cluster --region us-east-1      # AWS EKS
az aks get-credentials --resource-group meu-rg --name meu-aks        # Azure AKS
gcloud container clusters get-credentials meu-gke --region us-central1   # Google GKE
doctl kubernetes cluster kubeconfig save meu-cluster                  # DigitalOcean
```

Boas práticas:

- Dê **nomes claros** aos contextos (`prod-aws`, `hml-azure`, `dev-local`).
- Mantenha **uma credencial por ambiente** e com o menor privilégio necessário.
- Tenha cuidado com `prod`: confira o contexto antes de aplicar (`kubectl config current-context`).
- O kubeconfig contém credenciais; **nunca faça commit dele** no Git.

## **Como alternar entre os clusters**

```bash
kubectl config get-contexts                       # lista os contextos (o * marca o atual)
kubectl config current-context                    # mostra o contexto atual
kubectl config use-context prod                   # troca para outro contexto
kubectl config set-context --current --namespace=kubnews   # muda o namespace do contexto atual
kubectl config view                               # mostra a configuração mesclada
kubectl config delete-context hml                 # remove um contexto
kubectl config rename-context antigo novo         # renomeia
```

Executar um comando em outro cluster **sem trocar** o contexto atual:

```bash
kubectl get pods --context hml
kubectl get pods --kubeconfig ~/.kube/config-prod
```

### Combinar vários arquivos kubeconfig

A variável `KUBECONFIG` aceita uma lista de arquivos, que o `kubectl` mescla em uma só configuração:

```bash
export KUBECONFIG=~/.kube/config:~/.kube/config-prod:~/.kube/config-hml
kubectl config get-contexts

# gerar um único arquivo com tudo
kubectl config view --flatten > ~/.kube/config-unico
```

## **Ferramentas que ajudam no gerenciamento multicluster**

| Ferramenta | Para que serve |
|---|---|
| **kubectx / kubens** | Trocam de contexto (`kubectx prod`) e de namespace (`kubens kubnews`) com um comando curto e menu interativo (com `fzf`). É a mais usada no dia a dia. |
| **k9s** | Interface de terminal para navegar pelo cluster; troca de contexto com `:ctx`. |
| **Lens / OpenLens** | Interface gráfica que lista todos os clusters do kubeconfig e permite alternar entre eles. |
| **kube-ps1** | Mostra o contexto e o namespace atuais no prompt do terminal, o que evita errar de cluster. |
| **Rancher** | Plataforma que gerencia vários clusters (on-premise e nuvem) em um painel único, com autenticação e RBAC centralizados. |
| **Argo CD / Flux** | GitOps: implantam as mesmas aplicações em vários clusters a partir de um repositório Git. |
| **Cluster API / Karmada / Open Cluster Management** | Criam e operam frotas de clusters e distribuem workloads entre eles (federação). |
| **Cilium Cluster Mesh / Istio multi-cluster** | Conectam a rede e os serviços entre clusters diferentes. |

> Para começar: use **kubectx + kubens** e o **kube-ps1** para trocar de contexto com segurança. Quando a quantidade de clusters crescer, considere Rancher para gestão e Argo CD/Flux para os deploys.