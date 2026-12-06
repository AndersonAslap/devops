# 01 — Setup do Ingress Controller NGINX em bare metal (kind)

Guia para subir o **ingress-nginx** com o manifesto de **bare metal** num cluster kind e fazer ele atender na **porta 30000**, que é a porta mapeada para a porta 80 da máquina no `k8s/kind-config.yml`.

- Script de instalação: `scripts/setup-ingress-nginx.sh`
- App de teste: `k8s/app-teste-ingress.yml`

---

## 1. O que é um Ingress Controller

| Peça | O que é |
|---|---|
| **Ingress** | Um objeto do Kubernetes que guarda **regras** de roteamento HTTP: "host `app.local`, caminho `/api` → Service `api:80`". Sozinho, ele não faz nada |
| **Ingress Controller** | Um pod (aqui, um NGINX) que lê os objetos Ingress e se reconfigura para aplicar essas regras. É ele que recebe o tráfego de verdade |
| **IngressClass** | Diz qual controller cuida de qual Ingress. O ingress-nginx cria a classe `nginx`, então seus Ingress precisam de `ingressClassName: nginx` |

Sem um controller instalado, você pode criar quantos Ingress quiser e nenhum vai funcionar.

## 2. Por que "bare metal"

Em nuvem (EKS, GKE, DOKS...), o manifesto do ingress-nginx cria um Service do tipo **`LoadBalancer`**, e a nuvem entrega um IP público automaticamente.

Em **bare metal** (servidores próprios, VMs, kind, minikube) não existe ninguém para entregar esse IP. Um Service `LoadBalancer` ficaria eternamente com `EXTERNAL-IP <pending>`.

Por isso existe um manifesto específico para bare metal, que cria o Service do controller como **`NodePort`**: o Kubernetes abre uma porta (de 30000 a 32767) em **todos os nós**, e qualquer requisição nessa porta chega no pod do NGINX.

```text
Manifesto de nuvem       -> Service type: LoadBalancer  (precisa de um provedor de nuvem)
Manifesto de bare metal  -> Service type: NodePort      (funciona em qualquer lugar)
```

> Outras opções para bare metal: **MetalLB**, que fornece IPs para Services `LoadBalancer` em rede local, ou o controller com `hostNetwork: true`. Para estudo com kind, NodePort é o caminho mais simples.

## 3. O problema: a NodePort é sorteada

O manifesto de bare metal cria o Service assim (trecho):

```yaml
spec:
  type: NodePort
  ports:
    - name: http
      port: 80
      targetPort: http
    - name: https
      port: 443
      targetPort: https
```

Não há campo `nodePort`. Então o Kubernetes **sorteia** uma porta, por exemplo `80:31847/TCP`.

Só que o kind roda os nós dentro de containers Docker. Para o tráfego da sua máquina chegar no nó, a porta precisa estar mapeada no `kind-config.yml`, e lá só a porta **30000** está:

```yaml
- role: control-plane
  extraPortMappings:
    - containerPort: 30000   # porta dentro do nó (a NodePort)
      hostPort: 80           # porta na sua máquina
```

Se a NodePort sorteada for 31847, o `localhost:80` vai bater na porta 30000 do nó, onde não tem nada escutando.

## 4. O ajuste: fixar a NodePort em 30000

Depois de aplicar o manifesto, o script faz um `patch` no Service para fixar as portas:

```bash
kubectl -n ingress-nginx patch service ingress-nginx-controller --type=strategic -p '{
  "spec": {
    "ports": [
      { "port": 80,  "nodePort": 30000 },
      { "port": 443, "nodePort": 30443 }
    ]
  }
}'
```

- O patch do tipo `strategic` usa o campo `port` como chave para encontrar cada item da lista. Por isso só o `nodePort` muda, e o resto da porta continua igual.
- A porta HTTPS foi fixada em 30443 só para ficar previsível. Ela não está mapeada no kind. Se quiser HTTPS pelo `localhost:443`, adicione outro item em `extraPortMappings` (`containerPort: 30443`, `hostPort: 443`) e recrie o cluster.

Resultado esperado:

```text
NAME                       TYPE       CLUSTER-IP      EXTERNAL-IP   PORT(S)
ingress-nginx-controller   NodePort   10.96.124.232   <none>        80:30000/TCP,443:30443/TCP
```

> Alternativa ao patch: baixar o `deploy.yaml`, adicionar `nodePort: 30000` na mão e aplicar o arquivo local. Funciona, mas você fica com um YAML de ~670 linhas para manter. O patch deixa o manifesto oficial intacto.

## 5. Caminho completo de uma requisição

```text
curl http://localhost/
  │
  ▼  porta 80 da máquina (WSL)
  │  extraPortMappings 80 -> 30000
  ▼
nó meucluster-control-plane : 30000   (NodePort)
  │  kube-proxy encaminha para o pod do controller, em qualquer nó
  ▼
pod ingress-nginx-controller (ex.: em meucluster-worker2)
  │  NGINX consulta as regras dos objetos Ingress
  ▼
Service app-teste:80  ->  pods app-teste:8080
```

Um detalhe importante: o mapeamento de porta existe **só no control-plane**, mas o pod do controller pode cair em qualquer worker. Isso funciona porque uma NodePort fica aberta em **todos** os nós, e o kube-proxy encaminha o tráfego até o nó onde o pod está. Não é preciso forçar o controller a rodar no control-plane.

> Explicação detalhada de cada etapa (Docker, iptables do kube-proxy, rotas da CNI e o NGINX), com comandos para conferir cada uma: `02-como-o-trafego-chega-no-ingress.md`.

## 6. Passo a passo

### 6.1 Criar o cluster

```bash
kind create cluster --name meucluster --config k8s/kind-config.yml
kubectl get nodes
```

### 6.2 Rodar o script

```bash
./scripts/setup-ingress-nginx.sh           # só instala
./scripts/setup-ingress-nginx.sh --test    # instala e sobe a app de teste
```

O que o script faz, em ordem:

1. Confere se `kubectl` e `curl` existem e se há acesso ao cluster.
2. Confere se a porta 30000 já não está sendo usada por outro Service.
3. Aplica o manifesto bare metal oficial (`controller-v1.15.1`).
4. **Fixa a NodePort HTTP em 30000** (e a HTTPS em 30443) com `kubectl patch`.
5. Espera o deployment do controller ficar pronto.
6. Espera o **webhook de admissão** receber o certificado (explicação na seção 7).
7. Confere se a porta realmente ficou 30000.
8. Com `--test`: aplica `k8s/app-teste-ingress.yml` e faz `curl http://localhost/` até responder.

Variáveis que dá para trocar:

```bash
INGRESS_NGINX_VERSION=controller-v1.14.5 ./scripts/setup-ingress-nginx.sh
HTTP_NODE_PORT=31000 ./scripts/setup-ingress-nginx.sh   # lembre de mudar o kind-config.yml também
```

O script pode ser executado mais de uma vez sem problema (`apply` e `patch` não duplicam nada).

### 6.3 Testar manualmente

```bash
kubectl apply -f k8s/app-teste-ingress.yml
curl http://localhost/hostname      # responde com o nome do pod
kubectl get ingress
```

### 6.4 Remover

```bash
kubectl delete -f k8s/app-teste-ingress.yml
kubectl delete -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.15.1/deploy/static/provider/baremetal/deploy.yaml
```

O `delete -f` com o manifesto remove também os objetos de escopo do cluster (ClusterRole, ClusterRoleBinding, IngressClass e ValidatingWebhookConfiguration), que **não** são apagados ao remover só o namespace.

## 7. Os jobs de admissão (e uma pegadinha)

O manifesto cria dois Jobs:

| Job | O que faz |
|---|---|
| `ingress-nginx-admission-create` | Gera um certificado TLS e guarda num Secret |
| `ingress-nginx-admission-patch` | Grava esse certificado (`caBundle`) na `ValidatingWebhookConfiguration` |

O webhook valida cada Ingress antes de ele ser salvo (sintaxe de annotations, conflitos de host/path). Se você criar um Ingress **antes** do `caBundle` existir, o `kubectl apply` falha com erro de certificado (`x509`).

**Pegadinha:** esses Jobs têm `ttlSecondsAfterFinished`, ou seja, se apagam sozinhos pouco depois de terminar. Na primeira versão do script, a espera era `kubectl wait --for=condition=complete job --all`, e na segunda execução ela quebrava com:

```text
Error from server (NotFound): jobs.batch "ingress-nginx-admission-patch" not found
```

A correção foi esperar pelo **efeito** do job, e não pelo job: o script fica conferindo se o `caBundle` do webhook já foi preenchido.

```bash
kubectl get validatingwebhookconfiguration ingress-nginx-admission \
  -o jsonpath='{.webhooks[0].clientConfig.caBundle}'
```

## 8. Troubleshooting rápido

| Sintoma | Verificar |
|---|---|
| `curl localhost` dá `Connection refused` | NodePort não é 30000: `kubectl -n ingress-nginx get svc`. Ou o cluster foi criado sem o `kind-config.yml` |
| `404 Not Found` do nginx | O controller está ok, mas nenhum Ingress casa com o host/path. Confira `ingressClassName: nginx` e `kubectl describe ingress` |
| `503 Service Temporarily Unavailable` | O Service do backend não tem pods prontos: `kubectl get endpoints <service>` |
| `x509` / `failed calling webhook` ao criar Ingress | O `caBundle` ainda não foi gravado. Espere ou veja `kubectl -n ingress-nginx get jobs,pods` |
| `provided port is already allocated` no patch | Outro Service já usa a porta 30000: `kubectl get svc -A \| grep 30000` |
| Logs do controller | `kubectl -n ingress-nginx logs deploy/ingress-nginx-controller` |

## 9. Observação sobre o projeto ingress-nginx

O projeto **ingress-nginx** (o mantido pela comunidade Kubernetes, diferente do "NGINX Ingress Controller" da F5/NGINX Inc.) foi **aposentado**: a manutenção encerrou em março de 2026. As releases e os manifestos continuam disponíveis e servem bem para estudo, mas não recebem mais correções de segurança. Para produção, o caminho recomendado pela comunidade é migrar para a **Gateway API** ou para outro controller mantido.
