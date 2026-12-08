# Criando uma Application com manifesto (Directory) — One Page

## Em uma frase

Em vez de clicar na interface, eu escrevo a **Application em YAML** e aplico com `kubectl`. Aqui a ferramenta (**tool**) é o **Directory**: o Argo CD aplica os manifestos que estão numa pasta do repositório Git.

> Antes de começar, a application `webcolor` criada pela interface foi **deletada** (botão **DELETE** na interface).

---

## Primeiro: escolher a tool

| Tool | Como o manifesto final é gerado |
|------|---------------------------------|
| **Directory** | YAMLs puros dentro de uma pasta (igual ao que foi feito na interface). É o foco aqui. |
| **Helm** | A partir de um chart (próximo assunto). |
| **Kustomize** | A partir de bases e overlays (depois). |

---

## O manifesto básico (`app-webcolor.yaml`)

```yaml
apiVersion: argoproj.io/v1alpha1   # API do Argo CD (Application é um CRD)
kind: Application
metadata:
  name: webcolor
  namespace: argocd                # mesmo namespace onde o Argo CD foi instalado
spec:
  project: default
  source:                          # TARGET STATE: de onde vem a verdade
    repoURL: https://github.com/<seu-usuario>/<repo>.git
    path: k8s
    targetRevision: HEAD
  destination:                     # LIVE STATE: onde a aplicação vai rodar
    server: https://kubernetes.default.svc
    namespace: webcolor            # precisa já existir
```

| Campo | Equivale na interface a |
|-------|-------------------------|
| `metadata.name` | Application Name |
| `spec.project` | Project Name |
| `source.repoURL` / `path` / `targetRevision` | Repository URL / Path / Revision |
| `destination.server` / `namespace` | Cluster URL / Namespace |

**Pontos de atenção:**
- **`metadata.namespace: argocd`:** a Application deve ficar no namespace do Argo CD. Com a instalação padrão, só funciona assim. Dá para mudar, mas não é recomendado.
- **Repositório público:** por enquanto, sem credenciais. Repositório privado fica para a parte de segurança.
- **Namespace de destino:** com essa configuração, o Argo CD não cria o namespace. Crie antes (`kubectl create namespace webcolor`).
- **Sem `syncPolicy`:** o sync continua **manual**.

---

## Aplicar e sincronizar

```bash
kubectl apply -f app-webcolor.yaml
```

1. A application aparece na interface como `Missing` / `OutOfSync`, igual quando foi criada pela interface.
2. **SYNC → SYNCHRONIZE** e a aplicação sobe.
3. Mudei a imagem no Git (green → blue), fiz commit e push. Depois: **Refresh** → `OutOfSync` → **Sync**.

> Na tela principal (lista de applications), o **REFRESH APPS** pede para selecionar quais applications atualizar. Dentro da application, o Refresh vale só para ela.

---

## Recursos extras

### `info` e `labels`: informações sobre a application

```yaml
metadata:
  labels:
    curso: gitops                  # aparece direto no card da application
spec:
  info:                            # lista de nome/valor, parecido com env de um pod
    - name: projeto
      value: curso de GitOps
    - name: equipe
      value: plataforma
```

| | Onde aparece | Para que usar |
|---|---|---|
| **labels** | No card da application, já na lista (e servem de filtro) | Classificar e filtrar |
| **info** | Só em **APP DETAILS**, mais abaixo | Dono, equipe, e-mail do setor, unidade... (quanto mais informação, melhor) |

`info` não é exclusivo do Directory: também funciona com Helm e Kustomize.

### `directory.recurse`: buscar YAMLs em subpastas

Por padrão, o Argo CD aplica **só os YAMLs que estão direto no `path`**. Se eu organizar em subpastas, preciso ligar a recursividade.

```
k8s/
├── webcolor/
│   └── deployment.yaml
└── nginx/
    └── deployment.yaml
```

```yaml
spec:
  source:
    repoURL: https://github.com/<seu-usuario>/<repo>.git
    path: k8s
    targetRevision: HEAD
    directory:
      recurse: true
```

- **Por que `directory` não apareceu antes?** Sem configuração específica, o Argo CD usa o padrão do Directory. O bloco só é necessário quando quero mudar algo, como a recursividade.
- **O que aconteceu sem `recurse`:** ao mover os arquivos para subpastas, os recursos antigos ficaram **sem referência no Git** (ícone de lixeira). Dá para apagá-los na mão ou sincronizar com **Prune**, que remove do cluster o que não está mais no Git. Sync e prune serão vistos em detalhe depois.
- **Com `recurse: true` + Sync:** o Argo CD cria o webcolor **e** o nginx.

### `include` e `exclude`: escolher o que entra

Mesmo com recursividade, posso filtrar arquivos e pastas com padrões glob:

```yaml
    directory:
      recurse: true
      exclude: 'nginx/*'             # considera tudo, MENOS o nginx
```

```yaml
    directory:
      recurse: true
      include: 'nginx/*'             # considera SÓ o nginx
```

```yaml
    directory:
      recurse: true
      include: '{nginx/*,webcolor/*}'   # vários padrões: chaves + vírgula
```

| Opção | Efeito |
|-------|--------|
| `exclude` | Ignora os arquivos ou pastas indicados. |
| `include` | Considera **só** os arquivos ou pastas indicados. |
| `{a,b}` | Junta vários padrões numa regra só. |

> Ao deixar de considerar algo, os recursos já criados aparecem com a **lixeira** e só são removidos num sync com **Prune**.

---

## Resumo em 3 linhas

1. **Application em YAML:** `argoproj.io/v1alpha1`, `kind: Application`, no namespace `argocd`, com `project`, `source` (target state) e `destination` (live state).
2. **Aplicar:** `kubectl apply -f`. Com sync manual, continua sendo Refresh → Sync.
3. **Refinar o Directory:** `info` e `labels` para documentar, `recurse` para subpastas, `include` / `exclude` para escolher arquivos.
