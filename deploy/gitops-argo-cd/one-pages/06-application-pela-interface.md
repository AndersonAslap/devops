# Criando e gerenciando uma Application pela interface — One Page

## Em uma frase

Pela interface web do Argo CD eu crio uma **Application** dizendo **de onde** vêm os manifestos (Git) e **para onde** eles vão (cluster + namespace). Depois acompanho o status, sincronizo e, se precisar, faço rollback.

> Exemplo da aula: app **webcolor**, uma página web com fundo **azul** (blue) ou **verde** (green), conforme a imagem usada.

---

## A tela inicial

- **Applications:** lista de todas as applications gerenciadas pelo Argo CD (é o que importa aqui).
- **Settings, User Info, Documentation:** configurações, dados do usuário e links da documentação.
- Botões principais: **+ NEW APP**, **SYNC APPS** e **REFRESH APPS**.

---

## 1. Criar a application (+ NEW APP)

![Formulário New App](06-ui-new-app.svg)

| Seção | Campo | Valor na aula | Observação |
|-------|-------|---------------|------------|
| General | Application Name | `webcolor` | Nome da application. |
| General | Project Name | `default` | Toda application pertence a um **projeto**. No projeto dá para criar limites e políticas (visto mais à frente). |
| General | Sync Policy | `Manual` | Só sincroniza quando eu mandar. |
| Source | Tipo | Git | Também aceita repositório **Helm**. |
| Source | Repository URL | URL HTTPS do repositório | Na aula foi feito um **fork** do repositório de exemplo para poder alterá-lo. |
| Source | Path | `k8s` | Pasta com os manifestos (ex.: o deployment) que o Argo CD vai aplicar. |
| Destination | Cluster URL | `https://kubernetes.default.svc` | O próprio cluster onde o Argo CD roda. Dá para apontar para outros clusters (multi cluster). |
| Destination | Namespace | `webcolor` | Por padrão o Argo CD **não cria** o namespace. |
| Directory | Recurse, Include/Exclude | — | Opções para trabalhar com diretórios (não usadas agora). |

Clique em **CREATE** e a application aparece na lista.

---

## 2. Entender o status e sincronizar

![Status da application](06-ui-status-application.svg)

- **Logo após criar:** Health `Missing` (os recursos ainda não existem no cluster) e Sync `OutOfSync` (o cluster está diferente do Git).
- **Filtros na lateral:** por sync status, health status, labels, projetos, clusters e namespaces.
- **Sync:** botão **SYNC** e depois **SYNCHRONIZE**. A tela mostra as opções e os recursos que serão sincronizados.
- **Primeiro sync falhou:** `namespaces "webcolor" not found`. Correção:

```bash
kubectl create namespace webcolor
```

- **Sync de novo:** agora fica `Synced` e `Healthy`, e aparecem pod, endpoints e endpointslice.

---

## 3. Navegar pelo detalhe da application

![Detalhe e rollback](06-ui-detalhe-rollback.svg)

- **Modos de visualização:** árvore (tipo organograma), pods por nó, rede (service e endpoint, dá para testar o acesso) e tabela.
- **Clique em um recurso:** vejo detalhes, **eventos** e **logs**. É para consulta rápida, não para troubleshooting.
- **APP DETAILS:** parâmetros da application e o **manifesto** dela (dá para editar). Mostra como seria criar a mesma application de forma declarativa.
- Conferir no cluster:

```bash
kubectl get all -n webcolor
```

---

## 4. Mudar o repositório com sync manual

1. Altero o Git e faço **commit + push** (ex.: `replicas: 3`, depois imagem `blue` → `green`).
2. **Nada acontece sozinho**, porque o sync é manual.
3. **REFRESH:** o Argo CD compara Git x cluster e mostra `OutOfSync`.
4. **SYNC → SYNCHRONIZE:** aplica a mudança.
   - Com 3 réplicas, aparecem 3 pods.
   - Na troca de imagem, o Kubernetes cria um **novo ReplicaSet**. A página passa a ter fundo verde.

---

## 5. Rollback (HISTORY AND ROLLBACK)

- Lista todas as versões (revisões) já sincronizadas.
- Escolho uma versão anterior, clico em **Rollback** e confirmo: a versão blue volta a rodar.
- **Atenção:** o rollback muda **só o cluster**. O Git continua com a versão nova, então a application fica `OutOfSync`. O certo é corrigir o problema no repositório e depois sincronizar.

---

## Boa prática

A interface é ótima para **visualizar e acompanhar**. Mas criar applications clicando não combina com automação e DevOps. O próximo passo é criar a application com **manifestos**, de forma declarativa.

---

## Resumo em 3 linhas

1. **Criar:** nome + projeto + sync policy, **source** (Git + path) e **destination** (cluster + namespace, que precisa existir).
2. **Operar:** commit → **Refresh** → `OutOfSync` → **Sync** → `Synced` + `Healthy`.
3. **Voltar:** **History and Rollback** muda o cluster, mas não o Git.
