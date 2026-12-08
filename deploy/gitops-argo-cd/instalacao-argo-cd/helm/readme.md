### Instalação do ArgoCD - Helm (Material complementar)
Documentação:

https://argo-cd.readthedocs.io/en/stable/operator-manual/installation/#helm

Artifact Hub:

https://artifacthub.io/packages/helm/argo/argo-cd#installing-the-chart

Repositório no GitHub:

https://github.com/argoproj/argo-helm/tree/main/charts/argo-cd#installing-the-chart

---

## Passo a passo: Argo CD rodando localmente (k3d + Helm)

Ambiente usado: WSL2 com Docker, `k3d`, `kubectl` e `helm` instalados.

### 1. Criar o cluster k3d

```bash
k3d cluster create meucluster --servers 1 --agents 2 -p "8080:80@loadbalancer" --wait
kubectl get nodes
```

- **1 server + 2 agents = 3 nós.** O `values.yml` liga o `redis-ha`, que roda 3 réplicas do Redis, cada uma em um nó diferente (anti-afinidade obrigatória). Com menos de 3 nós, os pods do Redis ficam `Pending`.
- **Por que não 3 servers?** Com 3 servers o k3s sobe um etcd em cluster, que é pesado. Com 4,7 GB de RAM no WSL, a API do Kubernetes ficou respondendo `ServiceUnavailable`. Com 1 server o k3s usa SQLite e fica leve.
- `-p "8080:80@loadbalancer"` publica a porta 80 do Traefik (o Ingress Controller que já vem no k3s) na porta **8080** da máquina.

### 2. Adicionar o repositório Helm do Argo

```bash
helm repo add argo https://argoproj.github.io/argo-helm
helm repo update
```

### 3. Instalar o Argo CD

```bash
helm upgrade --install argo-cd argo/argo-cd --version 7.7.3 \
  -n argocd --create-namespace \
  -f values.yml \
  -f values-acesso-local.yml
```

- `values.yml`: configuração de alta disponibilidade (Redis HA, autoscaling do server e do repo-server).
- `values-acesso-local.yml`: cria um **Ingress** no Traefik para `argocd.localhost` e liga o `server.insecure` (só HTTP, sem TLS). Use isso apenas em laboratório.

Acompanhe até todos os pods ficarem `Running`:

```bash
kubectl -n argocd get pods -w
```

### 4. Acessar a interface web

Abra **http://argocd.localhost:8080** no navegador. Domínios `*.localhost` apontam para `127.0.0.1` no Chrome, no Edge e no Firefox, e o WSL2 repassa a porta para o Windows.

- **Usuário:** `admin`
- **Senha:** gerada na instalação. Para ver:

```bash
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo
```

> Depois de trocar a senha (User Info → Update Password), a documentação recomenda apagar o secret inicial:
> `kubectl -n argocd delete secret argocd-initial-admin-secret`

**Alternativa sem Ingress (port-forward):**

```bash
kubectl -n argocd port-forward svc/argo-cd-argocd-server 8443:443
# acesse https://localhost:8443 (aceite o certificado autoassinado)
```

### 5. Parar, retomar e remover

```bash
k3d cluster stop meucluster     # libera a memória, mantém tudo
k3d cluster start meucluster    # volta de onde parou
helm uninstall argo-cd -n argocd   # remove só o Argo CD
k3d cluster delete meucluster   # apaga o cluster inteiro
```
