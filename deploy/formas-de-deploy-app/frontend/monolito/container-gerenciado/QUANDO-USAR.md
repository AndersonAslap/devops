# ⚖️ Frontend em Container Gerenciado — Quando usar, quando não usar e trade-offs

> **Veredito:** é a **melhor opção na AWS para frontends SSR** quando você quer controle sobre a imagem e não quer administrar servidores: escala automática, deploy com rollback e integração com VPC. Para **SPA estática**, é desperdício — [CloudFront + S3](../cloudfront/README.md) faz melhor por uma fração do custo.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | Next.js/Nuxt/Remix com SSR/ISR, BFF no frontend, SEO dinâmico, acesso a APIs privadas na VPC |
| **Evite se** | SPA/SSG estático; orçamento mínimo com tráfego baixíssimo (custo fixo de Tasks + ALB) |
| **Complexidade operacional** | 🟩🟩⬜⬜⬜ (2/5) — App Runner 1/5 |
| **Custo base mínimo (HA)** | ~US$ 50–80/mês (2 Tasks pequenas + ALB) + CloudFront |
| **Tempo até o 1º deploy** | Horas |

---

## ✅ Quando usar

1. **SSR/ISR em produção** — SEO de páginas dinâmicas, conteúdo personalizado no servidor, *streaming*.
2. **Frontend com BFF** (route handlers, server actions) que precisa acessar **serviços privados** na VPC.
3. **Sem servidores para cuidar** — patches, AMIs e capacidade ficam com a AWS.
4. **Tráfego variável** — autoscaling por CPU/requisições com rollback automático.
5. **Empresa já usa ECS** para o backend — mesma plataforma, mesmo pipeline.

## ❌ Quando NÃO usar

1. **SPA/SSG** — servir arquivos estáticos a partir de containers 24×7 custa mais e performa pior que CDN.
2. **Tráfego muito baixo** e orçamento mínimo — Tasks e ALB têm custo fixo (avalie Amplify Hosting/Lambda, que cobram por uso).
3. **Necessidade de borda global com computação** — SSR em uma região; para renderizar perto do usuário, considere soluções de *edge* (Lambda@Edge, Vercel/Cloudflare).
4. **Time sem Docker** e sem interesse em aprender — Amplify Hosting abstrai mais.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| SSR sem administrar servidores | Custo fixo mínimo (Tasks + ALB) |
| Imagem portável, controle de runtime | Configurar CloudFront + S3 para assets corretamente |
| Acesso nativo à VPC (APIs internas) | ISR com várias Tasks exige cache compartilhado |
| Rolling/blue-green com rollback | Cold start de Tasks em scale-out (dezenas de segundos) |
| Mesmo modelo do backend (ECS) | *Lock-in* moderado (ECS/App Runner) |

### Onde rodar um Next.js na AWS

| Opção | Gerenciamento | SSR/ISR | Custo ocioso | Controle |
|---|---|---|---|---|
| **Amplify Hosting** | Máximo | ✅ (gerenciado) | Baixo (por uso) | Baixo |
| **App Runner** | Alto | ✅ | Médio | Médio |
| **ECS Fargate + CloudFront** | Médio | ✅ (cache compartilhado é com você) | Médio | Alto |
| **Lambda (OpenNext/SST)** | Alto | ✅ | ≈ 0 | Médio |
| **[EC2](../ec2/README.md)** | Baixo | ✅ | Alto | Máximo |

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 4/5 | `████████░░` |
| Suporte a SSR/ISR | 5/5 | `██████████` |
| Custo para SPA | 1/5 | `██░░░░░░░░` |
| Custo para SSR com tráfego | 4/5 | `████████░░` |
| Elasticidade | 4/5 | `████████░░` |
| Performance global (com CloudFront) | 4/5 | `████████░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Controle x Simplicidade para SSR
    x-axis Simples --> Complexo
    y-axis Pouco controle --> Muito controle
    quadrant-1 Controle com esforco
    quadrant-2 Ideal
    quadrant-3 Simples e opinativo
    quadrant-4 Evitar
    Amplify Hosting: [0.1, 0.25]
    App Runner: [0.2, 0.45]
    ECS Fargate: [0.45, 0.75]
    EC2: [0.75, 0.9]
    Kubernetes: [0.9, 0.88]
```

---

## 💰 Custo de referência (ordem de grandeza, us-east-1)

| Item | Aproximado/mês |
|---|---|
| 2 Tasks 0,5 vCPU / 1 GB ARM | ≈ US$ 30 |
| ALB | ≈ US$ 20–25 |
| CloudFront | Free tier cobre muitos sites |
| S3 (assets) | Centavos |
| **Total** | **≈ US$ 50–60** (vs. ~US$ 1–5 de uma SPA em CloudFront + S3) |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Na verdade, quase nada é SSR | Exportar estático (`output: 'export'`) → [CloudFront + S3](../cloudfront/README.md) |
| Tráfego quase zero na maior parte do tempo | Amplify Hosting / Lambda (OpenNext) |
| Muitas aplicações em containers e necessidade de plataforma | Kubernetes (EKS) |

## 🔁 Alternativas

- **AWS Amplify Hosting** — Next.js gerenciado com CI/CD e previews.
- **OpenNext + Lambda (SST)** — Next.js serverless na sua conta.
- **[EC2](../ec2/README.md)** — controle máximo.
- **Vercel / Netlify / Cloudflare** — fora da AWS, foco em frontend.

[⬅️ Como fazer o deploy](README.md) · [🎨 Voltar ao Frontend](../README.md)
