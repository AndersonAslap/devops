# CLAUDE.md

Orientações para o Claude Code (claude.ai/code) trabalhar neste repositório.

## O que é este repositório

Material didático **somente de documentação** (não há aplicação) sobre **formas de deploy** de backend e frontend. Todo o conteúdo é escrito em **português do Brasil**. O público são desenvolvedores e arquitetos que querem entender **como cada deploy funciona, como fazer e quando usar/não usar (trade-offs)**.

## Estrutura e convenções obrigatórias

```
backend/{monolito,distribuido,microsservicos}/{ec2,vm,eks,container-gerenciado,serverless,nginx}/
frontend/monolito/{ec2,vm,nginx,cloudfront,s3,containers,container-gerenciado}/
```

Cada pasta de cenário contém **exatamente** estes arquivos:

| Arquivo | Seções esperadas (nesta ordem) |
|---|---|
| `README.md` | Título com emoji + resumo em blockquote · link para `QUANDO-USAR.md` · `![...](arquitetura.svg)` · **1. Como funciona** (tabelas de componentes + diagramas Mermaid) · **2. Como fazer — passo a passo** (comandos e arquivos reais: AWS CLI, Terraform, SAM/CDK, YAML do Kubernetes, configs NGINX, pipelines GitHub Actions) · estratégias de atualização · observabilidade · checklist de produção · problemas comuns (tabela Sintoma/Causa/Correção) · rodapé de navegação |
| `QUANDO-USAR.md` | Veredito em blockquote · "Resumo em 30 segundos" (tabela) · ✅ Quando usar · ❌ Quando NÃO usar · ⚖️ Trade-offs (tabela "Você ganha / Você paga") · 📊 Avaliação por critério (notas 1–5 com barras `██████░░░░`) · 🗺️ `quadrantChart` Mermaid · 💰 Custo de referência · 🚦 Sinais de que é hora de mudar · 🔁 Alternativas · rodapé |
| `arquitetura.svg` | **Gerado** por `_ferramentas/diagramas.py` — nunca editar à mão |

Arquivos de nível superior: `README.md` (raiz, índice completo), `backend/README.md`, `backend/GUIA-DE-DECISAO.md`, `backend/<estilo>/README.md` (visão geral do estilo), `frontend/README.md`, `frontend/GUIA-DE-DECISAO.md`, `frontend/monolito/README.md`, `PROGRESSO.md`.

## Diagramas

- SVGs de arquitetura: edite a especificação em `_ferramentas/diagramas.py` (dicionário `D`, coordenadas em células de grade `(coluna, linha)`) e regenere:
  ```bash
  python3 _ferramentas/diagramas.py                                  # gera os SVGs
  python3 _ferramentas/diagramas.py --png /tmp/png                    # gera PNGs para revisar (requer cairosvg)
  ```
  Depois de mudar um diagrama, **gere o PNG e olhe o resultado** (sobreposição de rótulos, setas cruzando ícones). Regras práticas de layout: nó dentro de grupo precisa de `linha ≥ topo_do_grupo + 0.1`; grupos aninhados com `topo ≥ topo_externo + 0.25`; use `via` (pontos intermediários) e `lseg` (segmento do rótulo) para desviar setas.
- Novos tipos de ícone: adicione em `KINDS` (`svgkit.py`) usando a cor da categoria AWS e um glifo existente ou novo em `glyph()`.
- Diagramas dentro dos `.md` são **Mermaid** (flowchart, sequenceDiagram, stateDiagram, quadrantChart, xychart-beta, gantt, pie). Em `quadrantChart`, evite acentos e caracteres especiais nos rótulos dos pontos e títulos dos eixos.

## Estilo de escrita

- Português do Brasil, direto e didático; termos técnicos e nomes de serviços no original (Auto Scaling Group, Task Definition, Ingress).
- Sempre equilibrar **conceito + prática**: toda afirmação importante vem com um exemplo de comando/configuração ou um diagrama.
- Custos são **ordem de grandeza** (us-east-1, sob demanda) e devem dizer isso; não prometa preços exatos.
- Exemplos usam placeholders consistentes: conta `123456789012`, região `sa-east-1`, domínios `api.empresa.com` / `app.empresa.com`.
- Links internos são relativos e devem apontar para arquivos existentes; ao renomear algo, atualize os índices (`README.md` da raiz e guias de decisão).
- Emojis de seção seguem o padrão já usado (🖥️ EC2, 🗄️ VM, ☸️ EKS, 📦 container gerenciado, λ serverless, 🟩 NGINX, 🌍 CloudFront, 🪣 S3, 🐳 containers).

## Ao adicionar um novo cenário

1. Criar a pasta e os arquivos `README.md` e `QUANDO-USAR.md` seguindo as seções acima.
2. Adicionar a especificação do diagrama em `_ferramentas/diagramas.py`, gerar e revisar o PNG.
3. Atualizar: README do estilo/área, `GUIA-DE-DECISAO.md` correspondente e o índice do `README.md` da raiz.
4. Registrar a mudança no `PROGRESSO.md`.

## Verificações rápidas

```bash
# links relativos quebrados em todos os .md
python3 - <<'EOF'
import re, pathlib
for md in pathlib.Path('.').rglob('*.md'):
    for link in re.findall(r'\]\(([^)#]+?)(?:#[^)]*)?\)', md.read_text()):
        if link.startswith('http'): continue
        if not (md.parent / link).exists(): print(md, '->', link)
EOF
```
