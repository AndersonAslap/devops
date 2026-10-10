# 04 — Ciclo de vida de um release e comandos

## Índice

1. [Ciclo de vida](#1-ciclo-de-vida)
2. [install](#2-install)
3. [upgrade](#3-upgrade)
4. [rollback e history](#4-rollback-e-history)
5. [uninstall](#5-uninstall)
6. [Inspeção de releases](#6-inspeção-de-releases)
7. [Como o upgrade calcula as mudanças (3-way merge)](#7-como-o-upgrade-calcula-as-mudanças-3-way-merge)
8. [Hooks](#8-hooks)
9. [helm test](#9-helm-test)
10. [Flags importantes](#10-flags-importantes)
11. [Cola de comandos](#11-cola-de-comandos)

---

# 1. Ciclo de vida

```mermaid
stateDiagram-v2
    [*] --> pending_install: helm install
    pending_install --> deployed: sucesso
    pending_install --> failed: erro / timeout
    deployed --> pending_upgrade: helm upgrade
    pending_upgrade --> deployed: sucesso
    pending_upgrade --> failed: erro / timeout
    deployed --> pending_rollback: helm rollback
    pending_rollback --> deployed
    deployed --> superseded: nova revisão assume
    deployed --> uninstalling: helm uninstall
    uninstalling --> [*]
    failed --> pending_upgrade: helm upgrade (corrigido)
```

Cada operação cria uma **revisão** nova (1, 2, 3…). A revisão atual fica `deployed`; as anteriores, `superseded`.

# 2. install

```bash
helm install web-app ./web-app -n dev --create-namespace -f envs/values-dev.yaml
```

Cria o release `web-app` (revisão 1) no namespace `dev`. Se o nome já existir, falha. Por isso, em automação, usa-se **`upgrade --install`** (idempotente: instala se não existir, atualiza se existir).

# 3. upgrade

```bash
helm upgrade --install web-app ./web-app -n prod \
  -f envs/values-prod.yaml \
  --set image.tag=1.27.4-alpine \
  --atomic --timeout 5m
```

O que acontece: renderiza → calcula diff → aplica → grava revisão N+1. O rollout dos Pods (RollingUpdate) é feito pelo **Kubernetes**, não pelo Helm.

**Armadilha clássica: `--reuse-values`.** Reaproveita os values da revisão anterior e **ignora novos defaults do chart** (se o chart ganhou um parâmetro novo, ele não entra). Prefira **sempre informar os mesmos `-f` a cada upgrade** (declarativo e reproduzível), ou `--reset-then-reuse-values` (3.14+).

# 4. rollback e history

```bash
helm history web-app -n prod
# REVISION  STATUS      CHART          APP VERSION  DESCRIPTION
# 1         superseded  web-app-0.1.0  1.27-alpine  Install complete
# 2         superseded  web-app-0.1.0  1.27-alpine  Upgrade complete
# 3         deployed    web-app-0.1.1  1.27-alpine  Upgrade complete

helm rollback web-app 2 -n prod --wait      # volta ao estado da revisão 2
```

O rollback **cria uma nova revisão** (a 4, com o conteúdo da 2). Não "apaga" a história. Ele restaura os **manifestos e values** daquela revisão, não os **dados** (migrações de banco, por exemplo, não voltam).

# 5. uninstall

```bash
helm uninstall web-app -n dev            # remove todos os objetos do release e o histórico
helm uninstall web-app -n dev --keep-history   # mantém o histórico (permite rollback depois)
```

Para proteger um recurso (ex.: PVC com dados) da remoção, anote-o com `helm.sh/resource-policy: keep`. CRDs da pasta `crds/` também não são removidos.

# 6. Inspeção de releases

```bash
helm list -A                            # todos os releases de todos os namespaces
helm status web-app -n prod             # estado + NOTES.txt
helm get values web-app -n prod         # values que VOCÊ passou (usuário)
helm get values web-app -n prod --all   # values finais (defaults + seus)
helm get manifest web-app -n prod       # YAML aplicado
helm get notes web-app -n prod
helm get hooks web-app -n prod
```

`helm get manifest` é a **fonte da verdade** do que o Helm acha que aplicou, ótimo para comparar com `kubectl get ... -o yaml`.

# 7. Como o upgrade calcula as mudanças (3-way merge)

O Helm 3 usa um **merge de 3 vias** (o mesmo princípio do `kubectl apply`), comparando:

```mermaid
flowchart LR
    A["① Manifesto ANTIGO<br/>(revisão anterior)"] --> M{"3-way<br/>strategic merge"}
    B["② Manifesto NOVO<br/>(render atual)"] --> M
    C["③ Estado REAL<br/>(live, no cluster)"] --> M
    M --> P["Patch aplicado<br/>só nas diferenças"]
```

Isso significa que:

- Mudanças **feitas por fora** (ex.: `kubectl scale`, `kubectl edit`) em campos que **o chart também gerencia** são **sobrescritas** no próximo upgrade, e em campos que o chart **não toca** são preservadas.
- Por isso **não definimos `replicas`** quando há HPA/KEDA: o autoscaler "dono" do campo evita que o Helm o reponha a cada upgrade.
- **Recursos criados por fora** com o mesmo nome de um que o chart quer criar causam erro de *"invalid ownership metadata"*, pois o Helm exige as labels/annotations `app.kubernetes.io/managed-by=Helm` e `meta.helm.sh/release-name`.

# 8. Hooks

Hooks executam manifestos (normalmente `Job`) em **momentos do ciclo de vida**, definidos por annotations:

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: "{{ include "web-app.fullname" . }}-migrate"
  annotations:
    "helm.sh/hook": pre-upgrade,pre-install
    "helm.sh/hook-weight": "-5"                      # ordem (menor primeiro)
    "helm.sh/hook-delete-policy": before-hook-creation,hook-succeeded
spec: ...
```

| Hook | Quando roda |
|------|-------------|
| `pre-install` / `post-install` | Antes / depois de criar os recursos |
| `pre-upgrade` / `post-upgrade` | Antes / depois do upgrade |
| `pre-rollback` / `post-rollback` | Em rollbacks |
| `pre-delete` / `post-delete` | Em uninstall |
| `test` | Em `helm test` |

Uso típico: **migração de banco** (`pre-upgrade`). Cuidados:

- Hooks **não são gerenciados** como parte do release (não são removidos no uninstall se não houver `delete-policy`).
- O Helm **bloqueia** até o hook (Job) terminar; defina `activeDeadlineSeconds` e `backoffLimit`.
- A migração deve ser **retrocompatível**: durante o rolling update, versão antiga e nova da app rodam juntas.
- Com Argo CD, hooks Helm são traduzidos para os hooks do Argo (veja [08](08-cicd-e-gitops.md)).

# 9. helm test

Cria os Pods com `helm.sh/hook: test` e reporta sucesso se terminarem com exit code 0:

```bash
helm test web-app -n dev --logs
```

Use como **smoke test** pós-deploy na pipeline (o Pod de teste deve ser leve e rápido).

# 10. Flags importantes

| Flag | Efeito | Quando usar |
|------|--------|-------------|
| `-n, --namespace` | Namespace do release | Sempre explícito |
| `--create-namespace` | Cria o namespace se faltar | Dev/preview |
| `-f, --values` | Arquivo(s) de values (repetível) | Values por ambiente |
| `--set k=v` | Override pontual | Tag de imagem vinda da pipeline |
| `--wait` | Espera recursos ficarem prontos | Sempre em CI |
| `--atomic` | `--wait` + **rollback automático** se falhar | **Produção** |
| `--timeout` | Tempo máximo do `--wait` (padrão 5m) | Ajuste ao tempo real de rollout |
| `--dry-run=client\|server` | Simula; `server` valida no API server | Pré-validação |
| `--debug` | Saída detalhada | Troubleshooting |
| `--history-max N` | Quantas revisões guardar | Padrão 10 |
| `--version` | Versão do chart a instalar | Charts de repositório/OCI |
| `--force` | Recria recursos em caso de conflito | Evite; destrutivo |
| `--cleanup-on-fail` | Remove recursos novos se o upgrade falhar | Com `--atomic` já é coberto |

> `--wait` considera pronto: Deployments com réplicas disponíveis, Services com endpoint, PVCs bound etc. **Não** garante que a aplicação está saudável além das probes, então boas `readinessProbe` são essenciais.

# 11. Cola de comandos

```bash
# Criar / validar / renderizar
helm create meu-chart
helm lint ./web-app --strict -f envs/values-prod.yaml
helm template web-app ./web-app -f envs/values-dev.yaml
helm template web-app ./web-app -s templates/ingress.yaml -f envs/values-prod.yaml

# Instalar / atualizar (idempotente)
helm upgrade --install web-app ./web-app -n dev --create-namespace -f envs/values-dev.yaml --wait

# Ver diferenças antes de aplicar (plugin: helm plugin install https://github.com/databus23/helm-diff)
helm diff upgrade web-app ./web-app -n prod -f envs/values-prod.yaml

# Histórico e rollback
helm history web-app -n prod
helm rollback web-app 3 -n prod --wait

# Inspeção
helm list -A
helm get values web-app -n prod --all
helm get manifest web-app -n prod

# Remover
helm uninstall web-app -n dev

# Empacotar e publicar
helm package ./web-app                         # gera web-app-0.1.0.tgz
helm push web-app-0.1.0.tgz oci://registry.exemplo.com/charts
```

Próximo: [05 — Ambiente não produtivo](05-ambiente-nao-produtivo.md)
