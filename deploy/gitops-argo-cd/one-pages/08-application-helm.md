# Criando uma Application com Helm — One Page

## Em uma frase

Com a tool **Helm**, a Application aponta para um **chart** num repositório Helm. O Argo CD gera os manifestos a partir do chart e mantém a **release** sincronizada. Os valores do chart podem ser passados por **parameters** (como `--set`) ou por **arquivos values** (como `-f`).

> Exemplo da aula: instalar o **Prometheus** usando o chart da **Prometheus Community**, encontrado no **Artifact Hub** (o principal catálogo de repositórios e charts Helm).
> Pré-requisito: saber o básico de Helm (chart, repositório, release, values).

---

## 1. Application básica com Helm (valores padrão do chart)

No Artifact Hub, a tela **Install** do chart mostra o endereço do repositório. Em vez de rodar `helm repo add`, eu coloco esse endereço direto na Application.

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: prometheus
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://prometheus-community.github.io/helm-charts   # repositório HELM (não Git)
    chart: prometheus                                             # nome do chart
    targetRevision: 25.30.1                                       # versão do CHART
    helm:
      releaseName: prometheus                                     # nome da release
  destination:
    server: https://kubernetes.default.svc
    namespace: monitoramento
```

| Campo | Significado |
|-------|-------------|
| `repoURL` | Endereço do repositório Helm. |
| `chart` | Só o nome do chart. Em `prometheus-community/prometheus`, `prometheus-community` é o nome local do repositório e `prometheus` é o chart. |
| `targetRevision` | **Versão do chart.** Sempre fixe uma versão (pode ser mais nova ou mais antiga, conforme seu ambiente). Sem versão fixa, você tem os mesmos problemas de uma imagem sem tag. |
| `helm.releaseName` | Nome da release Helm. Use o que fizer sentido. |
| `destination.namespace` | `monitoramento`. É boa prática separar os ambientes por namespace. |

Comparando com a application do Directory: lá o `source` tinha `path` e um repositório Git. Aqui ele tem `chart` e um repositório Helm.

### Aplicar e sincronizar

```bash
kubectl apply -f app-prometheus.yaml
kubectl create namespace monitoramento     # o Argo CD não cria o namespace por padrão
```

1. A application `prometheus` aparece na lista, indicando que usa um repositório Helm (a `webcolor` usa Git).
2. O primeiro **Sync** dá `Sync failed`, porque o namespace `monitoramento` não existia (de propósito). Depois de criar o namespace, o Sync funciona.
3. Com os valores padrão, o service é **ClusterIP**: não tem IP externo. Para testar:

```bash
kubectl get service -n monitoramento
kubectl port-forward service/prometheus-server 8080:80 -n monitoramento
# acessar http://localhost:8080
```

---

## 2. Personalizar o chart

No Helm há duas formas de passar valores. As duas existem no Argo CD:

| Helm | Argo CD | Quando usar |
|------|---------|-------------|
| `helm install --set chave=valor` | `helm.parameters` | Ajustar um ou outro valor específico. |
| `helm install -f values.yaml` | `helm.valueFiles` | Configuração mais detalhada, com muitos valores. |

**Onde descobrir os nomes dos valores:** na página do chart no Artifact Hub, aba de valores (values schema). Dá para copiar o caminho do valor, já no formato certo (ex.: `server.service.type`).

### 2a. `parameters` (equivalente ao `--set`)

```yaml
  source:
    repoURL: https://prometheus-community.github.io/helm-charts
    chart: prometheus
    targetRevision: 25.30.1
    helm:
      releaseName: prometheus
      parameters:
        - name: server.service.type
          value: LoadBalancer
```

`kubectl apply` → `OutOfSync` → **Sync**. O service do Prometheus ganha **IP externo** e passa a ser acessível direto.
> Na aula foi usado um cluster AKS (nuvem). Rodando localmente, use `NodePort` em vez de `LoadBalancer`.

### 2b. `values.yaml` no Git + múltiplas fontes (`sources`)

**Por que não colocar o values dentro da Application?** Dá para fazer, mas não é recomendado:
- **Criar a application** e **configurar a aplicação** são responsabilidades diferentes.
- Com o values num repositório Git, a equipe responsável pela ferramenta altera a configuração com **pull request, aprovação e histórico**, que são os benefícios do GitOps.

**Arquivo no repositório Git** (`prometheus/values.yaml`):

```yaml
server:
  service:
    type: LoadBalancer
```

**Application com duas fontes**: o chart vem do repositório Helm e o values vem do repositório Git.

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: prometheus
  namespace: argocd
spec:
  project: default
  sources:                                    # "sources" no plural: vira uma LISTA
    - repoURL: https://prometheus-community.github.io/helm-charts
      chart: prometheus
      targetRevision: 25.30.1                 # aqui: versão do chart
      helm:
        releaseName: prometheus
        valueFiles:
          - $values/prometheus/values.yaml    # $values = a fonte com ref "values"
    - repoURL: https://github.com/<seu-usuario>/<repo>.git
      targetRevision: HEAD                    # aqui: branch/commit do Git
      ref: values                             # nome desta fonte
  destination:
    server: https://kubernetes.default.svc
    namespace: monitoramento
```

| Peça | O que faz |
|------|-----------|
| `sources` | Substitui `source`. Cada item da lista é uma fonte. |
| `ref: values` | Dá um nome à fonte Git para ela ser referenciada. |
| `$values/...` | O `$` referencia a fonte pelo nome. O resto é o caminho do arquivo dentro do repositório. |
| `valueFiles` | É uma lista: dá para combinar vários arquivos values. |
| `targetRevision` | Muda de sentido conforme a fonte: **versão do chart** na fonte Helm, **branch ou commit** na fonte Git. |

Depois: `kubectl apply` → **Refresh** → `OutOfSync` → **Sync**. O service volta a ter IP externo, agora vindo do values no Git.

> Na aula, o professor primeiro tirou o `parameters` e sincronizou (o IP externo sumiu). Assim deu para provar que a mudança veio mesmo do `values.yaml`.

**Cuidados:**
- Na época da aula, **múltiplas fontes** era um recurso **beta**. Confira na documentação da sua versão do Argo CD.
- Não abuse de várias fontes. Para cenários complexos existem padrões melhores, como **App of Apps** (visto mais à frente).
- Mesmo assim, é melhor do que colocar o values dentro da Application.

---

## Resumo em 3 linhas

1. **Helm na Application:** `repoURL` (repositório Helm) + `chart` + `targetRevision` (versão fixa do chart) + `helm.releaseName`.
2. **Valores pontuais:** `helm.parameters` (nome/valor), igual ao `--set`.
3. **Valores completos:** `values.yaml` no Git, com `sources` + `ref: values` + `valueFiles: [$values/caminho]`.
