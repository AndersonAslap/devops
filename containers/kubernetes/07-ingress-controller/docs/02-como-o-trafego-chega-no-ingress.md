# 02 — Como o `localhost` chega no NGINX sem port-forward

Depois de instalar o ingress-nginx (guia `01-setup-ingress-nginx-bare-metal.md`), acessar `http://localhost` já mostra uma página do NGINX, sem nenhum `kubectl port-forward`. Este documento explica cada etapa desse caminho.

**Resumo:** não é preciso port-forward porque o caminho já fica montado de forma permanente por duas configurações:

1. O **`extraPortMappings`** no `k8s/kind-config.yml`, aplicado na criação do cluster.
2. O **Service NodePort na porta 30000**, criado pelo ingress-nginx com o ajuste do script.

---

## Visão geral: o caminho em 5 etapas

```text
navegador/curl → localhost:80
   │ ① Docker publica a porta 80 da máquina no container do nó
   ▼
container "meucluster-control-plane" : 30000
   │ ② kube-proxy intercepta a NodePort 30000 (regras iptables)
   ▼
DNAT → IP do pod do controller (ex.: 10.244.3.2:80)
   │ ③ a CNI (kindnet) roteia até o nó onde o pod está
   ▼
pod ingress-nginx-controller (em meucluster-worker2)
   │ ④ o NGINX compara host/path com as regras dos Ingress
   ▼
Service da app → pod da app       (ou 404 do NGINX se nenhuma regra casar)
```

---

## ① kind + Docker: porta 80 da máquina → porta 30000 do nó

No kind, cada **nó do Kubernetes é um container Docker**. Rode `docker ps` e você vai ver `meucluster-control-plane`, `meucluster-worker` etc.

Isto aqui no `kind-config.yml`:

```yaml
extraPortMappings:
  - containerPort: 30000
    hostPort: 80
```

vira, na criação do cluster, o mesmo que um `docker run -p 0.0.0.0:80:30000` no container do control-plane. O Docker publica a porta: escuta na porta 80 da máquina (com o `docker-proxy` e regras iptables de DNAT) e repassa tudo para a porta 30000 **dentro** do container do nó.

Para conferir:

```bash
docker port meucluster-control-plane
# 30000/tcp -> 0.0.0.0:80
```

Esse mapeamento existe desde o `kind create cluster`. Ele só não respondia nada antes porque ninguém escutava na 30000 dentro do nó. Ele só pode ser definido na criação: para mudar, é preciso recriar o cluster.

> **Bônus WSL:** se você acessa pelo navegador do Windows, há mais um salto. O WSL2 repassa automaticamente o `localhost` do Windows para o `localhost` da VM Linux (o recurso `localhostForwarding`). Por isso `http://localhost` no Windows também funciona.

## ② kube-proxy: a NodePort 30000 vira o IP do pod

Quando o script fixou `nodePort: 30000` no Service `ingress-nginx-controller`, o **kube-proxy** (um DaemonSet que roda em **todos** os nós) viu a mudança e criou regras iptables em cada nó, mais ou menos assim:

```text
KUBE-NODEPORTS: tcp dport 30000  →  KUBE-SVC-xxxx (Service ingress-nginx-controller:80)
KUBE-SVC-xxxx                    →  KUBE-SEP-yyyy (endpoint 10.244.3.2:80)
KUBE-SEP-yyyy                    →  DNAT para 10.244.3.2:80
```

Ponto importante: **não existe nenhum processo escutando na porta 30000**. Não é um servidor, é uma regra no kernel. Quando o pacote chega na porta 30000 do nó, o iptables troca o destino pelo IP do pod (DNAT) antes de qualquer programa ver o pacote.

Para ver as regras dentro do nó:

```bash
docker exec meucluster-control-plane iptables -t nat -L KUBE-NODEPORTS -n | grep 30000
```

É por isso que a ordem não importa: o mapeamento ① foi criado antes e o Service depois. No momento em que a NodePort passou a existir, as duas pontas se encaixaram.

## ③ CNI: o pacote atravessa para outro nó

O mapeamento do kind existe **só no control-plane**, mas o pod do controller pode estar num worker (no teste, ficou no `meucluster-worker2`). Funciona mesmo assim porque:

- A NodePort fica aberta em **todos** os nós, não só onde o pod roda.
- Depois do DNAT, o destino é `10.244.3.2`, que é o IP do pod. A CNI do kind (**kindnet**) cria rotas entre os nós: "a faixa `10.244.3.0/24` fica no worker2". O pacote vai pela rede Docker interna até o worker2 e de lá entra no pod.
- Na volta, o caminho é desfeito (SNAT/conntrack) e a resposta sai pelo control-plane e pela porta 80 da máquina.

Para ver as rotas criadas pela CNI:

```bash
docker exec meucluster-control-plane ip route | grep 10.244
```

## ④ NGINX: o que aparece na tela

O pod do controller é um NGINX de verdade. Ele observa os objetos `Ingress` pela API do Kubernetes e gera um `nginx.conf` sozinho. Para ver o arquivo gerado:

```bash
kubectl -n ingress-nginx exec deploy/ingress-nginx-controller -- cat /etc/nginx/nginx.conf | less
```

- **Se nenhum Ingress casar** com o host/path pedido (ou se não houver nenhum Ingress), o NGINX responde pelo *default backend*: a página **`404 Not Found` com "nginx" no rodapé**. É isso que aparece logo depois de instalar, e já prova que as etapas ① a ③ funcionam.
- **Se um Ingress casar**, o NGINX faz proxy para os pods do Service indicado. Ele manda direto para os IPs dos pods (lê os Endpoints), sem passar pelo ClusterIP.

---

## Comparação com `kubectl port-forward`

| | `kubectl port-forward` | NodePort + `extraPortMappings` |
|---|---|---|
| Como funciona | Um túnel: `kubectl` → API server → kubelet → pod, por uma conexão HTTP/SPDY | Rede comum: Docker + iptables + rotas da CNI |
| Duração | Só enquanto o comando está rodando no terminal | Permanente, enquanto o cluster existir |
| Quem pode acessar | Só a sua máquina, por padrão `127.0.0.1` | Qualquer um que alcance a porta 80 (o `listenAddress: "0.0.0.0"` abre para a rede) |
| Uso | Debug pontual de um pod ou Service | Simular um tráfego de entrada "de verdade" |

O `port-forward` é um atalho manual e temporário. Com NodePort + `extraPortMappings`, a infraestrutura de rede fica montada, que é como um cluster bare metal real recebe tráfego. Num servidor físico, o papel do "Docker publicando a porta" seria de um load balancer externo ou de um firewall apontando para a NodePort dos nós.

## Verificando cada etapa na prática

```bash
docker port meucluster-control-plane                              # ① mapeamento 80 → 30000
kubectl -n ingress-nginx get svc ingress-nginx-controller         # ② NodePort 30000
kubectl -n ingress-nginx get endpoints ingress-nginx-controller   # ② IP do pod que recebe o DNAT
kubectl -n ingress-nginx get pod -o wide                          # ③ em qual nó o pod está
curl -i http://localhost/                                         # ④ cabeçalho "Server: nginx"
```
