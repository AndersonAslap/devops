# 03 — Templates e Values

O motor de templates do Helm é o **Go template** (`text/template`) mais a biblioteca de funções **Sprig**. Os exemplos vêm do chart [`exemplo/web-app`](exemplo/web-app).

## Índice

1. [Sintaxe básica](#1-sintaxe-básica)
2. [Objetos built-in](#2-objetos-built-in)
3. [Pipelines e funções](#3-pipelines-e-funções)
4. [Controle de fluxo](#4-controle-de-fluxo)
5. [Espaços em branco e indentação](#5-espaços-em-branco-e-indentação)
6. [include vs template](#6-include-vs-template)
7. [Precedência dos values](#7-precedência-dos-values)
8. [Padrões úteis](#8-padrões-úteis)
9. [Funções avançadas: required, tpl, lookup](#9-funções-avançadas-required-tpl-lookup)
10. [Depuração de templates](#10-depuração-de-templates)

---

# 1. Sintaxe básica

Tudo que está dentro de `{{ }}` é código; o resto é texto copiado literalmente.

```yaml
image: {{ .Values.image.repository }}:{{ .Values.image.tag }}
{{/* isto é um comentário e não aparece na saída */}}
```

O ponto (`.`) é o **contexto atual**. No topo do arquivo, `.` contém todos os objetos built-in.

# 2. Objetos built-in

| Objeto | Conteúdo | Exemplo |
|--------|----------|---------|
| `.Values` | Values mesclados (defaults + `-f` + `--set`) | `.Values.replicaCount` |
| `.Release` | Dados da instalação | `.Release.Name`, `.Release.Namespace`, `.Release.Revision`, `.Release.IsInstall`, `.Release.IsUpgrade`, `.Release.Service` |
| `.Chart` | Conteúdo do `Chart.yaml` | `.Chart.Name`, `.Chart.Version`, `.Chart.AppVersion` |
| `.Capabilities` | O que o cluster suporta | `.Capabilities.KubeVersion.Version`, `.Capabilities.APIVersions.Has "autoscaling/v2"` |
| `.Template` | Dados do arquivo atual | `.Template.Name`, `.Template.BasePath` |
| `.Files` | Acesso a arquivos do chart (não-templates) | `.Files.Get "config/app.conf"` |

> Chaves de `.Values` seguem a capitalização do YAML (`.Values.replicaCount`). Já `.Chart.*` usa a primeira letra maiúscula (`.Chart.Name`, mesmo que no arquivo seja `name`).

# 3. Pipelines e funções

O pipe `|` passa o resultado de um lado como **último argumento** da função do outro:

```yaml
app: {{ .Values.name | upper | quote }}       # "MEU-APP"
tag: {{ .Values.image.tag | default .Chart.AppVersion | quote }}
```

Funções mais usadas:

| Função | Para quê | Exemplo |
|--------|----------|---------|
| `default` | Valor padrão se vazio | `default "latest" .Values.tag` |
| `quote` / `squote` | Coloca aspas (evita `true`/`123` virarem tipo errado) | `{{ .Values.x \| quote }}` |
| `toYaml` | Converte mapa/lista em YAML | `{{ toYaml .Values.resources }}` |
| `nindent N` | Quebra de linha + indenta N espaços | `{{ toYaml . \| nindent 8 }}` |
| `indent N` | Só indenta | |
| `include` | Executa named template e devolve string (pipeable) | `{{ include "x.labels" . }}` |
| `trunc`, `trimSuffix`, `replace` | Texto | `trunc 63 \| trimSuffix "-"` |
| `printf` | Formatação | `printf "%s-%s" .a .b` |
| `sha256sum` | Hash | usado em `checksum/config` |
| `b64enc` / `b64dec` | Base64 | Secrets |
| `required` | Falha se vazio | `required "msg" .Values.x` |
| `fail` | Aborta com mensagem | `fail "valor inválido"` |
| `empty`, `not`, `and`, `or`, `eq`, `ne`, `lt`, `gt` | Lógica | `and .Values.a .Values.b` |
| `has`, `list`, `dict`, `merge`, `keys` | Coleções | |

Lista completa: [Sprig](https://masterminds.github.io/sprig/) e [funções do Helm](https://helm.sh/docs/chart_template_guide/function_list/).

# 4. Controle de fluxo

## if / else

```yaml
{{- if .Values.ingress.enabled }}
apiVersion: networking.k8s.io/v1
kind: Ingress
...
{{- end }}
```

São considerados **falsos**: `false`, `0`, string vazia, `nil`, lista vazia e mapa vazio. Por isso `{{- if .Values.config }}` é falso se `config: {}`.

Operadores: `{{ if and .Values.a (not .Values.b) }}`, `{{ if eq .Values.service.type "NodePort" }}`.

## with (muda o escopo)

```yaml
{{- with .Values.nodeSelector }}
nodeSelector:
  {{- toYaml . | nindent 2 }}      {{/* aqui "." é .Values.nodeSelector */}}
{{- end }}
```

Além de mudar o escopo, `with` **só renderiza se o valor não for vazio**; é o idioma ideal para blocos opcionais. Dentro do `with`, para acessar o escopo raiz use `$`: `{{ $.Release.Name }}`.

## range (loop)

```yaml
data:
  {{- range $chave, $valor := .Values.config }}
  {{ $chave }}: {{ $valor | quote }}
  {{- end }}
```

Com lista: `{{- range .Values.ingress.hosts }}` (dentro, `.` é cada item). Para acessar o raiz dentro do loop, **guarde em variável antes**:

```yaml
{{- $fullname := include "web-app.fullname" . }}
{{- range .Values.ingress.hosts }}
  name: {{ $fullname }}     {{/* "." agora é o host */}}
{{- end }}
```

## Variáveis

`{{ $porta := .Values.service.port }}` (atribuir) e `{{ $porta = 8080 }}` (reatribuir).

# 5. Espaços em branco e indentação

YAML é sensível a indentação, e o template gera linhas em branco onde há `{{ }}`. Duas ferramentas resolvem:

- **`{{-`** remove espaços/quebras **antes** da tag; **`-}}`** remove **depois**.
- **`nindent N`** insere newline + indentação N, essencial para blocos multilinha.

```yaml
# ❌ Ruim: indentação quebrada
labels:
{{ include "web-app.labels" . }}

# ✅ Bom
labels:
  {{- include "web-app.labels" . | nindent 2 }}
```

Regra de bolso: **toda linha que só contém controle** (`if`, `with`, `range`, `end`, `define`) começa com `{{-`; e **`toYaml`/`include` multilinha sempre com `nindent`**.

Quando algo dá errado, `helm template ... --debug` mostra o YAML inválido gerado.

# 6. include vs template

| | `template` | `include` |
|---|---|---|
| Resultado | Insere direto na saída | Devolve **string** |
| Pode usar pipe (`\| nindent`) | ❌ | ✅ |

Use **sempre `include`** (é o que permite `| nindent`).

# 7. Precedência dos values

Do **menor** para o **maior** (o último vence):

```mermaid
flowchart LR
    A["1. values.yaml<br/>do chart"] --> B["2. values.yaml<br/>do chart pai<br/>(se for subchart)"]
    B --> C["3. -f arquivo1.yaml"]
    C --> D["4. -f arquivo2.yaml<br/>(o último -f ganha)"]
    D --> E["5. --set / --set-string<br/>--set-file"]
    style E fill:#d4edda,stroke:#28a745
```

```bash
helm upgrade --install web-app ./web-app \
  -f envs/values-prod.yaml \          # sobrescreve defaults
  --set image.tag=1.27.4-alpine       # sobrescreve até o arquivo
```

Merge de **mapas** é recursivo (campos não mencionados permanecem). **Listas são substituídas inteiras**, nunca mescladas. Ex.: se `values-prod.yaml` define `ingress.hosts`, a lista padrão some.

Sintaxe do `--set`: `a.b=1`, `lista[0].nome=x`, `a={1,2,3}`, `chave\.com=valor` (escape de ponto). Para valores complexos, **prefira arquivos** (`-f`), pois `--set` é difícil de revisar.

# 8. Padrões úteis

**Pods reiniciam quando o ConfigMap muda** (Kubernetes não faz isso sozinho):

```yaml
annotations:
  checksum/config: {{ include (print $.Template.BasePath "/configmap.yaml") . | sha256sum }}
```

Quando `config` muda, o hash muda → o template do Pod muda → o Deployment faz *rolling update*.

**Réplicas controladas pelo autoscaler** (evita o Helm "brigar" com o HPA/KEDA a cada upgrade):

```yaml
{{- if not (or .Values.autoscaling.enabled .Values.keda.enabled) }}
replicas: {{ .Values.replicaCount }}
{{- end }}
```

**Imagem por digest > tag > appVersion** (helper `web-app.image`).

**Recurso opcional com bloco opcional**: `with` + `toYaml` (como em `nodeSelector`, `tolerations`).

**Validação cruzada** (impossível no JSON Schema):

```yaml
{{- if and .Values.autoscaling.enabled .Values.keda.enabled }}
{{- fail "autoscaling.enabled e keda.enabled são mutuamente exclusivos" }}
{{- end }}
```

# 9. Funções avançadas: required, tpl, lookup

**`required`**: exige valor sem default; falha com mensagem clara.

```yaml
host: {{ required "Informe ingress.host (--set ingress.host=...)" .Values.ingress.host }}
```

**`tpl`**: renderiza uma *string de values* como template (permite `{{ .Release.Name }}` dentro do values):

```yaml
# values.yaml
hostname: "{{ .Release.Name }}.exemplo.com"
# template
host: {{ tpl .Values.hostname . }}
```

**`lookup`**: consulta o cluster durante o render (ex.: reaproveitar um Secret existente).

```yaml
{{- $s := lookup "v1" "Secret" .Release.Namespace "meu-secret" }}
```

⚠️ `lookup` retorna **vazio** em `helm template` e `--dry-run` (sem cluster), então não torne a lógica essencial dependente dele.

# 10. Depuração de templates

```bash
helm template web-app ./web-app -f envs/values-dev.yaml          # renderiza tudo
helm template web-app ./web-app -s templates/deployment.yaml     # só um arquivo
helm template web-app ./web-app --debug                          # mostra YAML mesmo se inválido
helm install web-app ./web-app --dry-run=server                  # renderiza + valida no API server (3.13+)
helm lint ./web-app --strict -f envs/values-prod.yaml            # lint com os values do ambiente
```

Truque para inspecionar uma variável: `{{ printf "%#v" .Values.config | fail }}` (aborta mostrando o conteúdo).

Próximo: [04 — Ciclo de vida e comandos](04-ciclo-de-vida-e-comandos.md)
