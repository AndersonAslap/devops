# 07 — Dependências, repositórios e registries OCI

## Índice

1. [Dependências (subcharts)](#1-dependências-subcharts)
2. [Repositórios de charts (HTTP)](#2-repositórios-de-charts-http)
3. [Registries OCI](#3-registries-oci)
4. [Versionamento (SemVer)](#4-versionamento-semver)
5. [Fluxo de publicação](#5-fluxo-de-publicação)
6. [Segurança da cadeia de suprimentos](#6-segurança-da-cadeia-de-suprimentos)
7. [Umbrella chart vs. releases separados](#7-umbrella-chart-vs-releases-separados)

---

# 1. Dependências (subcharts)

Um chart pode depender de outros (ex.: sua app precisa de Redis). Declare em `Chart.yaml`:

```yaml
dependencies:
  - name: redis
    version: "19.6.x"                     # faixa SemVer
    repository: https://charts.bitnami.com/bitnami
    condition: redis.enabled              # liga/desliga via values
    alias: cache                          # (opcional) nome usado nos values
```

```bash
helm dependency update ./web-app    # baixa para charts/ e gera Chart.lock
helm dependency build ./web-app     # reconstrói exatamente o que está no Chart.lock (use na CI)
```

Os values do subchart ficam sob a chave com o nome dele:

```yaml
redis:
  enabled: true
  architecture: standalone
  auth:
    existingSecret: web-app-redis
```

Valores globais compartilhados entre pai e subcharts ficam em `global:` e são lidos como `.Values.global.x` em todos.

```mermaid
flowchart TB
    subgraph PAI["Chart web-app (pai)"]
        T["templates/ da app"]
    end
    subgraph SUB["charts/redis (subchart)"]
        RT["templates/ do redis"]
    end
    PAI -- "dependencies em Chart.yaml" --> SUB
    V["values.yaml<br/>redis: {...}<br/>global: {...}"] --> PAI
    V -- "chave 'redis' vira .Values do subchart" --> SUB
    PAI & SUB --> REL["UM único release<br/>(tudo instalado/removido junto)"]
```

**Commite o `Chart.lock`** e use `helm dependency build` na pipeline para builds reproduzíveis. Não commite `charts/*.tgz` se for baixá-los na CI.

> **Banco de dados como subchart em produção?** Normalmente não. O ciclo de vida de um banco (backup, upgrade, HA) é diferente do da aplicação; prefira um serviço gerenciado ou um operator dedicado. Subchart de banco é ótimo para **dev/preview**; use `condition` para desligá-lo em prod.

# 2. Repositórios de charts (HTTP)

Um repositório clássico é um servidor HTTP com um `index.yaml` e arquivos `.tgz`.

```bash
helm repo add kedacore https://kedacore.github.io/charts
helm repo update
helm search repo kedacore/keda --versions | head      # versões disponíveis
helm pull kedacore/keda --version 2.16.0 --untar      # baixar e inspecionar o código
helm show values kedacore/keda > keda-values.yaml     # ver todos os values configuráveis
```

Para hospedar o seu: GitHub Pages + [chart-releaser](https://github.com/helm/chart-releaser), ChartMuseum ou Harbor. Hoje o caminho mais usado é o OCI (próxima seção).

> **Antes de instalar chart de terceiros**: `helm show values`, `helm pull --untar` e leia os templates. Fixe a **versão do chart** (`--version`) e revise as mudanças a cada atualização com `helm diff`.

# 3. Registries OCI

Desde o Helm 3.8 charts são armazenados como **artefatos OCI**, no mesmo tipo de registry das imagens (Docker Hub, GHCR, ECR, ACR, GAR, Harbor). Vantagem: um único sistema de armazenamento, autenticação e permissões para imagens e charts.

```bash
# Login (credencial do registry)
helm registry login ghcr.io -u <usuario>

# Empacotar e publicar
helm package ./web-app                                   # → web-app-0.1.0.tgz
helm push web-app-0.1.0.tgz oci://ghcr.io/minha-org/charts

# Usar
helm pull    oci://ghcr.io/minha-org/charts/web-app --version 0.1.0
helm install web-app oci://ghcr.io/minha-org/charts/web-app --version 0.1.0 -n dev -f envs/values-dev.yaml
```

Diferenças práticas: não há `helm repo add`/`index.yaml`; a referência é a URL completa `oci://…/<nome>` e a versão é a **tag** do artefato (por isso `--version` é obrigatório na prática).

```mermaid
flowchart LR
    DEV["Dev/CI"] -- "helm package" --> TGZ["web-app-0.4.2.tgz"]
    TGZ -- "helm push oci://" --> OCI[("Registry OCI<br/>ghcr.io/minha-org/charts/web-app:0.4.2")]
    OCI -- "helm pull / install --version" --> CD["Pipeline de deploy / Argo CD / Flux"]
    CD --> K8S["Cluster"]
```

# 4. Versionamento (SemVer)

O `version` do `Chart.yaml` deve seguir [SemVer](https://semver.org/lang/pt-BR/): `MAJOR.MINOR.PATCH`.

| Mudança no chart | Incremente | Exemplo |
|------------------|------------|---------|
| Correção sem alterar interface de values | PATCH | `0.4.1 → 0.4.2` |
| Novo parâmetro/recurso **opcional** (retrocompatível) | MINOR | `0.4.2 → 0.5.0` |
| Remoção/renomeação de value, mudança de comportamento padrão | **MAJOR** | `0.5.0 → 1.0.0` |

- **Todo merge que altera o chart muda o `version`** (um registry não aceita sobrescrever a mesma versão de forma confiável, e cache esconde mudanças). Automatize: a CI falha se o chart mudou e a versão não.
- `appVersion` é informativo e normalmente atualizado pela pipeline de release da aplicação.
- Documente breaking changes (CHANGELOG / `README.md`), pois quem consome o chart tem `values-prod.yaml` próprio.

# 5. Fluxo de publicação

```mermaid
flowchart LR
    PR["Pull Request no chart"] --> L["helm lint --strict<br/>(todos os values-*.yaml)"]
    L --> T["helm template + kubeconform"]
    T --> UT["helm unittest (opcional)"]
    UT --> CT["Instala em kind (chart-testing: ct install)"]
    CT --> M["Merge na main"]
    M --> PK["helm package"]
    PK --> SG["Assina (cosign)"]
    SG --> PUB["helm push oci://"]
    PUB --> TAG["Tag Git: web-app-0.4.2"]
```

Ferramentas úteis:

| Ferramenta | Função |
|------------|--------|
| [chart-testing (`ct`)](https://github.com/helm/chart-testing) | Lint + instalação de charts alterados em cluster kind; verifica bump de versão |
| [helm-unittest](https://github.com/helm-unittest/helm-unittest) | Testes unitários dos templates (asserts sobre o YAML renderizado) |
| [kubeconform](https://github.com/yannh/kubeconform) | Valida o YAML renderizado contra schemas da API |
| [helm-docs](https://github.com/norwoodj/helm-docs) | Gera README com a tabela de values a partir dos comentários |
| [helm-diff](https://github.com/databus23/helm-diff) | Mostra o que mudaria num upgrade |

# 6. Segurança da cadeia de suprimentos

- **Fixe versões** de charts de terceiros e revise antes de atualizar.
- Use **registry privado/espelho** para charts e imagens usados em produção (evita dependência de internet pública e rate limit).
- **Assinatura**: `helm package --sign` + `helm verify` (provenance PGP) ou, para OCI, **cosign** (`cosign sign` / `cosign verify`) com política de admissão (Kyverno/Connaisseur) exigindo assinatura.
- Faça **scan** de imagens e de manifestos (Trivy: `trivy config` sobre o render, `trivy image`).
- Credenciais de registry na pipeline com permissão mínima (push só na CI; pull para o cluster).

# 7. Umbrella chart vs. releases separados

| Abordagem | Como é | Quando usar |
|-----------|--------|-------------|
| **Chart por serviço** (releases separados) | Cada microserviço tem seu chart e seu release | **Padrão.** Deploys independentes, rollback isolado |
| **Umbrella chart** | Chart "guarda-chuva" que lista vários serviços como dependências | Plataforma/produto instalado como um todo; ambientes efêmeros completos |
| **Library chart** (`type: library`) | Só helpers/templates compartilhados, sem recursos próprios | Padronizar labels, probes, segurança em dezenas de charts |

Cuidado com umbrella charts: um único release significa que **um upgrade mexe em todos os serviços** e o rollback volta tudo junto.

Próximo: [08 — CI/CD e GitOps](08-cicd-e-gitops.md)
