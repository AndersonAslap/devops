# Troubleshooting 01 — Falha no `etcd-join` ao criar cluster com kind

**Data:** 14/11/2026
**Ambiente:** WSL2 (kernel 6.18), 12 vCPUs, **4,7 GiB de RAM**, 2 GiB de swap, Docker 28.5.1, kind v0.33.0, imagem `kindest/node:v1.37.0`
**Comando executado:**

```bash
kind create cluster --name meucluster --config k8s/kind-config.yml
```

---

## 1. Sintoma

A criação do cluster parava na etapa **"Joining more control-plane nodes"** e terminava com erro (exit code 1). O kind apaga os containers automaticamente quando falha, então nada sobrava para inspecionar.

Trecho final da saída:

```text
I1114 19:07:32.087868  317 etcd.go:603] [etcd] Member 1032eb805b43792b is not started yet. Waiting for it to be started.
...
error: error execution phase etcd-join: error creating local etcd static pod manifest file:
the etcd member 1032eb805b43792b is not started
```

Ou seja: o **segundo control-plane** (`meucluster-control-plane2`) tentou entrar no cluster do etcd e o membro novo não ficou pronto dentro do tempo limite do `kubeadm join`.

## 2. Configuração original

```yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
    extraPortMappings:
      - containerPort: 30000
        hostPort: 80
        listenAddress: "0.0.0.0"
        protocol: TCP
  - role: control-plane
  - role: control-plane
  - role: worker
  - role: worker
  - role: worker
```

São **7 containers**: 3 control-planes + 3 workers + 1 load balancer (HAProxy), que o kind cria automaticamente sempre que há mais de um control-plane.

## 3. Investigação

| Passo | O que foi verificado | Resultado |
|---|---|---|
| 1 | Clusters ou containers antigos do kind | Nenhum: não era conflito de nome |
| 2 | Porta 80 do host já em uso | Livre: não era conflito de `hostPort` |
| 3 | Limites de inotify (`fs.inotify.max_user_*`) | 524288 / 128: valores adequados, não era a causa |
| 4 | Disco | 930 GB livres: não era falta de espaço |
| 5 | Recriação com `--retain` para manter os nós e ler os logs do etcd | Nessa tentativa o cluster **subiu**. A falha é **intermitente** |
| 6 | Logs do etcd no control-plane líder | `leader failed to send out heartbeat on time; took too long, leader is overloaded likely from slow disk` e muitos `apply request took too long` (o esperado é 100 ms; foram de 130 a 250 ms) |
| 7 | Consumo por nó (`docker stats`) | Cada control-plane usa **700 a 890 MiB**, cerca de **2,35 GiB só para os 3**. A memória livre do WSL caiu para **~66 MiB** |

## 4. Causa raiz

**Falta de recursos para um control-plane em alta disponibilidade (HA) com 3 membros de etcd num WSL com 4,7 GiB de RAM.**

O mecanismo:

1. Cada control-plane roda o próprio etcd, kube-apiserver, controller-manager e scheduler. É o tipo de nó mais pesado.
2. O etcd usa consenso **Raft**: toda escrita precisa ser gravada em disco (fsync) e confirmada pela maioria dos membros. Os 3 etcd dividem o mesmo disco virtual e a mesma memória do WSL.
3. Com a memória quase esgotada (outros containers também estavam rodando no Docker), o IO e o agendamento de CPU ficam lentos. O líder atrasa os heartbeats e o membro novo demora para sincronizar.
4. O `kubeadm join` espera o membro novo ficar "started" por um tempo fixo. Se a sincronização passa desse tempo, o join falha com `etcd member ... is not started`.

Por isso o erro é **intermitente**: depende da carga do host naquele momento. Às vezes passa, às vezes não, e mesmo quando passa o cluster fica no limite.

> Observação: 3 control-planes só fazem sentido para estudar HA do próprio plano de controle. Para o assunto deste módulo (**Ingress Controller**), um control-plane basta. O tráfego de Ingress passa pelos workers e pelo NodePort, não pelo etcd.

## 5. Correção aplicada

Arquivo `k8s/kind-config.yml`: **os 2 control-planes extras foram removidos**. O resto ficou igual (3 workers e o `extraPortMappings` 30000 → 80).

```yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
    extraPortMappings:
      - containerPort: 30000
        hostPort: 80
        listenAddress: "0.0.0.0"
        protocol: TCP
  - role: worker
  - role: worker
  - role: worker
```

## 6. Critério de correção

A escolha seguiu estes critérios, nesta ordem:

1. **Atacar a causa raiz, não o sintoma.** Aumentar timeouts ou repetir o comando até passar "funcionaria" às vezes, mas o cluster continuaria instável (etcd sobrecarregado causa erros aleatórios no apiserver depois). Tirar a carga resolve o problema de verdade.
2. **Remover o componente mais caro e menos necessário.** Os control-planes extras eram o maior consumo (~1,6 GiB) e não trazem nada para o objetivo da aula. Os workers custam ~50 MiB cada em repouso e são onde os pods da aplicação e o Ingress Controller vão rodar, então foram mantidos.
3. **Mudança mínima.** Só os nós extras saíram. O mapeamento de porta 30000 → 80 (usado para acessar o NodePort do Ingress pelo `localhost`) foi preservado exatamente como estava.
4. **Validar reproduzindo.** A correção só foi considerada pronta depois de recriar o cluster do zero com o mesmo comando e confirmar o resultado (seção 7).

Alternativas descartadas:

| Alternativa | Por que não |
|---|---|
| Aumentar a memória do WSL (`.wslconfig` → `memory=8GB`) | Ajuda, mas mexe na máquina inteira e não muda o fato de que HA é desnecessário para a aula. Continua sendo uma opção se você quiser estudar HA (ver seção 8) |
| Parar os outros containers do Docker | Alívio temporário que depende de lembrar de fazer isso toda vez |
| Repetir até funcionar | Não corrige nada: o etcd continua sobrecarregado |

## 7. Validação

```text
$ kind create cluster --name meucluster --config k8s/kind-config.yml
 ✓ Ensuring node image (kindest/node:v1.37.0)
 ✓ Preparing nodes 📦 📦 📦 📦
 ✓ Writing configuration
 ✓ Starting control-plane
 ✓ Installing CNI
 ✓ Installing StorageClass
 ✓ Joining worker nodes
Set kubectl context to "kind-meucluster"
real    0m52s

$ kubectl get nodes
NAME                       STATUS   ROLES           AGE   VERSION
meucluster-control-plane   Ready    control-plane   33s   v1.37.0
meucluster-worker          Ready    <none>          16s   v1.37.0
meucluster-worker2         Ready    <none>          16s   v1.37.0
meucluster-worker3         Ready    <none>          16s   v1.37.0
```

- Todos os pods de `kube-system` ficaram `Running`.
- Memória disponível no WSL depois da criação: **~2,8 GiB** (antes, com HA: ~2,2 GiB disponíveis e só ~66 MiB livres).
- Não existe mais o container `external-load-balancer`, porque ele só é criado quando há mais de um control-plane.

## 8. Se quiser estudar HA de control-plane no futuro

1. Aumente a memória do WSL em `C:\Users\<usuario>\.wslconfig`:
   ```ini
   [wsl2]
   memory=8GB
   ```
   Depois rode `wsl --shutdown` no PowerShell e abra o WSL de novo.
2. Pare os containers que não estiver usando (`docker stop ...`).
3. Use 3 control-planes com **no máximo 1 worker** para limitar o consumo.

## 9. Comandos úteis para diagnosticar falhas do kind

```bash
# Manter os nós mesmo se a criação falhar (para conseguir ler os logs)
kind create cluster --name meucluster --config k8s/kind-config.yml --retain

# Logs do etcd dentro de um nó
docker exec meucluster-control-plane2 sh -c 'crictl logs --tail 50 $(crictl ps -a --name etcd -q | head -1)'

# Exportar todos os logs do cluster para uma pasta
kind export logs ./kind-logs --name meucluster

# Consumo de cada nó
docker stats --no-stream $(docker ps -q --filter label=io.x-k8s.kind.cluster)

# Memória do WSL
free -h
```
