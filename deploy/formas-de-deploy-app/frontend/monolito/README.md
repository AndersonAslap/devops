# 🎨 Frontend Monolito — Formas de Deploy

> Um **frontend monolito** é **uma aplicação web única**, com um só repositório, um só build e um só deploy. A primeira pergunta para escolher onde implantá-lo é: **o build gera só arquivos estáticos, ou precisa de um servidor rodando?**

![Mapa de deploy de frontend](mapa-de-deploy.svg)

## 1. Estático (SPA/SSG) × Servidor (SSR)

```mermaid
flowchart TB
    subgraph EST["📄 Estático — SPA ou SSG"]
        direction LR
        B1["npm run build"] --> D1["dist/<br/>index.html<br/>assets/app.3f9a.js<br/>assets/app.8c1d.css"]
        D1 --> H1["Qualquer servidor de arquivos<br/>S3 · CloudFront · NGINX"]
    end
    subgraph SSR["⚙️ Dinâmico — SSR / ISR"]
        direction LR
        B2["next build"] --> D2["servidor Node.js<br/>+ assets estáticos"]
        D2 --> H2["Precisa de processo rodando<br/>EC2 · VM · Container · Fargate"]
    end
```

| Tipo | Exemplos | O que é implantado | Onde roda o HTML |
|---|---|---|---|
| **SPA** (Single Page App) | React (Vite), Vue, Angular, Svelte | Arquivos estáticos | No **navegador** (JavaScript monta a tela) |
| **SSG** (Static Site Generation) | Next.js `output: 'export'`, Astro, Gatsby, Hugo | Arquivos estáticos (HTML pré-gerado) | Gerado **no build** |
| **SSR** (Server-Side Rendering) | Next.js, Nuxt, Remix, SvelteKit, Angular SSR | **Servidor Node.js** + assets | No **servidor**, a cada requisição |
| **ISR/híbrido** | Next.js (revalidate) | Servidor + cache | Servidor, com cache e regeneração |

> 💡 **Regra prática:** se o resultado do build é uma pasta `dist/`/`build/`/`out/` com `index.html`, você tem um site **estático** e pode usar as opções mais baratas e simples (S3 + CloudFront). Se precisa de `node server.js`/`next start`, você precisa de **computação**.

## 2. Conceitos que valem para todas as formas

### Cache: o segredo de um deploy de frontend

```mermaid
flowchart LR
    I["index.html<br/>Cache-Control: no-cache"] -->|referencia| A["/assets/app.3f9a.js<br/>Cache-Control: max-age=31536000, immutable"]
    I --> C["/assets/app.8c1d.css<br/>immutable"]
```

| Arquivo | Política | Motivo |
|---|---|---|
| `index.html` (e outros HTML) | `no-cache` (revalida sempre) | É ele que aponta para a versão nova |
| Assets com **hash no nome** | `max-age=31536000, immutable` | Nome muda a cada build; pode cachear "para sempre" |
| Assets sem hash (`favicon.ico`, `robots.txt`) | Curto (ex.: 1 h) | Não mudam de nome |

**Deploy atômico:** envie **primeiro os assets novos**, **depois o `index.html`**. Assim ninguém recebe um HTML que aponta para arquivos que ainda não existem. Mantenha os assets antigos por alguns dias (usuários com a aba aberta ainda os pedem).

### Roteamento de SPA (*fallback*)

Uma SPA com rotas como `/pedidos/42` não tem arquivo `pedidos/42` no servidor. O servidor precisa **devolver `index.html`** para qualquer rota desconhecida (e o roteador JavaScript resolve):

| Plataforma | Como configurar |
|---|---|
| NGINX | `try_files $uri $uri/ /index.html;` |
| S3 website | `ErrorDocument = index.html` (retorna **404** — ruim para SEO/monitoramento) |
| CloudFront | **CloudFront Function** reescrevendo para `/index.html` (recomendado) ou *custom error response* 403/404 → `/index.html` com 200 |

### Configuração por ambiente

Builds de SPA **embutem** variáveis no JavaScript (`VITE_API_URL`, `NEXT_PUBLIC_*`). Duas estratégias:

1. **Um build por ambiente** — simples, mas o artefato de staging ≠ produção.
2. **Build único + `config.json` em runtime** — o app busca `/config.json` ao iniciar; cada ambiente publica o seu. Permite **promover o mesmo artefato**.

### Chamando o backend: mesma origem ou CORS?

| Abordagem | Como | Prós | Contras |
|---|---|---|---|
| **Mesma origem** (`app.empresa.com/api`) | Proxy no NGINX ou *behavior* `/api/*` no CloudFront | Sem CORS, cookies simples | Acopla roteamento |
| **Outra origem** (`api.empresa.com`) | Chamada direta | Independência | Precisa de CORS e cuidado com cookies |

## 3. As 7 formas de deploy deste material

| Forma | Ideia | Serve SPA | Serve SSR | Doc |
|---|---|:-:|:-:|---|
| 🪣 **S3** | Bucket como site estático | ✅ | ❌ | [s3/](s3/README.md) |
| 🌍 **CloudFront** | CDN global na frente do S3 (padrão recomendado) | ✅ | ✅ (como cache na frente de origem SSR) | [cloudfront/](cloudfront/README.md) |
| 🟩 **NGINX** | Servidor web configurado para SPA + proxy da API | ✅ | ✅ (como proxy) | [nginx/](nginx/README.md) |
| 🗄️ **VM** | VM Linux com NGINX, em qualquer lugar | ✅ | ✅ | [vm/](vm/README.md) |
| 🖥️ **EC2** | ASG + ALB, NGINX (SPA) ou Node (SSR) | ✅ | ✅ | [ec2/](ec2/README.md) |
| 🐳 **Containers** | Imagem Docker (NGINX ou Node) em host com Docker/Compose | ✅ | ✅ | [containers/](containers/README.md) |
| 📦 **Container gerenciado** | ECS Fargate / App Runner, ideal para SSR | ⚠️ (possível, mas caro) | ✅ | [container-gerenciado/](container-gerenciado/README.md) |

## 4. Comparativo rápido

| Critério | S3 | CloudFront+S3 | NGINX/VM | EC2 | Containers | Container gerenciado |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| Custo para site estático | 🟢 centavos | 🟢 baixo | 🟡 | 🔴 | 🟡 | 🔴 |
| HTTPS próprio | 🔴 | 🟢 | 🟢 | 🟢 | 🟢 | 🟢 |
| Performance global | 🔴 | 🟢 | 🔴 | 🔴 | 🔴 | 🟡 (com CDN) |
| Operação | 🟢 | 🟢 | 🔴 | 🔴 | 🟡 | 🟢 |
| SSR | 🔴 | 🟡 | 🟢 | 🟢 | 🟢 | 🟢 |
| Controle/regras HTTP | 🔴 | 🟡 | 🟢 | 🟢 | 🟢 | 🟡 |

## 5. Árvore de decisão

```mermaid
flowchart TD
    A{O build gera só<br/>arquivos estáticos?} -->|Sim| B{Produção com<br/>domínio e HTTPS?}
    B -->|Sim| C[🌍 CloudFront + S3 ★]
    B -->|Não: protótipo/interno| D[🪣 S3 website]
    A -->|Não: SSR| E{Quer administrar<br/>servidores?}
    E -->|Não| F[📦 Container gerenciado<br/>ECS Fargate / App Runner<br/>+ CloudFront]
    E -->|Sim| G{Fora da AWS ou<br/>on-prem?}
    G -->|Sim| H[🗄️ VM + 🟩 NGINX<br/>ou 🐳 Containers]
    G -->|Não| I[🖥️ EC2 + ALB]
```

➡️ Veja também o [guia de decisão do frontend](../GUIA-DE-DECISAO.md).
