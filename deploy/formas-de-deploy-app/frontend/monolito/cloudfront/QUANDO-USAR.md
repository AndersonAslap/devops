# ⚖️ Frontend com CloudFront + S3 — Quando usar, quando não usar e trade-offs

> **Veredito:** é o **padrão recomendado** para qualquer SPA/site estático em produção na AWS: HTTPS, performance global, segurança (bucket privado, WAF, cabeçalhos), custo baixo e **zero servidores**. Também é a camada de borda ideal **na frente de frontends SSR**. Os trade-offs estão em **cache** (invalidação, versões) e em **personalização limitada** na borda.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | SPAs e sites estáticos em produção; usuários em várias regiões; CDN na frente de SSR/API |
| **Evite se** | App 100% SSR sem nada cacheável e usuários numa única região (ganho pequeno); rede interna sem internet |
| **Complexidade operacional** | 🟩🟩⬜⬜⬜ (1,5/5) |
| **Custo típico** | US$ 0–20/mês para a maioria dos sites (free tier de 1 TB e 10 M req/mês) |
| **Tempo até o 1º deploy** | 1–2 horas (incluindo certificado e DNS) |

---

## ✅ Quando usar

1. **Qualquer SPA/SSG em produção** — HTTPS, HTTP/2 e HTTP/3, compressão e cache na borda prontos.
2. **Usuários em várias regiões** — latência baixa no mundo todo.
3. **Segurança** — bucket privado (OAC), WAF, Shield Standard contra DDoS, cabeçalhos de segurança gerenciados.
4. **Mesma origem para frontend e API** — `/api/*` como behavior elimina CORS.
5. **Picos de tráfego** (lançamentos, campanhas) — a CDN absorve sem nenhum ajuste.
6. **Na frente de SSR** ([container gerenciado](../container-gerenciado/README.md), [EC2](../ec2/README.md)) para cachear assets e aliviar a origem.

## ❌ Quando NÃO usar

1. **Aplicações internas em rede privada** sem acesso à internet — CloudFront é público (há opções com VPC origins, mas o acesso do usuário ainda é pela internet).
2. **Conteúdo 100% personalizado por usuário e sem assets cacheáveis** — o ganho da CDN é pequeno (ainda útil para TLS/WAF).
3. **Necessidade de lógica de servidor pesada na borda** — CloudFront Functions são limitadas (< 1 ms, sem rede); Lambda@Edge é mais caro e lento para deploy.
4. **Equipe que precisa trocar arquivos e ver na hora sem invalidar cache** — exige disciplina de versionamento de assets.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Performance global e alta disponibilidade | Complexidade de cache (TTL, invalidação, versões) |
| HTTPS gratuito (ACM), HTTP/3, compressão | Certificado obrigatoriamente em us-east-1 |
| Bucket privado + WAF + Shield | Propagação de mudanças de configuração leva minutos |
| Custo muito baixo, sem servidores | Debug de "por que este arquivo está velho?" |
| Mesma origem para API (sem CORS) | Funções na borda com limites rígidos |
| Free tier generoso | Logs e métricas ficam em us-east-1 |

### CloudFront Functions × Lambda@Edge

| | CloudFront Functions | Lambda@Edge |
|---|---|---|
| Uso típico | Rewrite de URL, headers, redirects, A/B simples | Autenticação, chamadas de rede, geração de conteúdo |
| Tempo máximo | < 1 ms | 5 s (viewer) / 30 s (origin) |
| Acesso à rede/corpo | ❌ | ✅ |
| Custo | US$ 0,10 por milhão | ~6× mais + duração |
| Deploy | Segundos | Minutos (replicação) |

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 5/5 | `██████████` |
| Performance global | 5/5 | `██████████` |
| Segurança | 5/5 | `██████████` |
| Custo | 5/5 | `██████████` |
| Flexibilidade de regras | 3/5 | `██████░░░░` |
| SSR | 2/5 | `████░░░░░░` (como cache na frente) |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Performance global x Esforco operacional
    x-axis Pouco esforco --> Muito esforco
    y-axis Performance local --> Performance global
    quadrant-1 Global mas trabalhoso
    quadrant-2 Ideal
    quadrant-3 Simples e local
    quadrant-4 Evitar
    CloudFront + S3: [0.15, 0.92]
    S3 website: [0.05, 0.25]
    NGINX em VM: [0.7, 0.2]
    EC2 + ALB: [0.75, 0.3]
    Fargate SSR + CloudFront: [0.45, 0.8]
```

---

## 💰 Custo de referência (ordem de grandeza)

| Item | Preço aproximado |
|---|---|
| Free tier permanente | 1 TB de transferência + 10 milhões de requisições HTTP(S) + 2 M de execuções de Functions por mês |
| Transferência além do free tier (América do Norte/Europa) | ≈ US$ 0,085 por GB (Brasil/América do Sul é mais caro, ≈ US$ 0,11) |
| Requisições HTTPS | ≈ US$ 0,01 por 10.000 |
| S3 → CloudFront | Grátis |
| WAF | US$ 5/mês por Web ACL + US$ 1 por regra + US$ 0,60 por milhão de requisições |
| Planos *flat-rate* (pacotes com CDN + WAF + DNS) | Alternativa de preço fixo mensal oferecida pela AWS para sites |

**Exemplo:** 500 mil visitas/mês × 1,5 MB = 750 GB → **dentro do free tier** → custo ≈ WAF (~US$ 10) + S3 (centavos).

---

## 🚦 Sinais de que é hora de mudar / complementar

| Sinal | Ação |
|---|---|
| Precisa renderizar no servidor (SEO dinâmico, personalização) | Adicionar origem SSR ([container gerenciado](../container-gerenciado/README.md)) atrás do mesmo CloudFront |
| Regras de borda complexas demais | Mover lógica para a origem ou usar Lambda@Edge com moderação |
| Previews por PR, CI/CD pronto, SSR gerenciado | AWS Amplify Hosting |

## 🔁 Alternativas

- **AWS Amplify Hosting** — usa CloudFront + S3 por baixo, com CI/CD e SSR gerenciados.
- **Cloudflare Pages / Vercel / Netlify** — fora da AWS, experiência de desenvolvedor excelente.
- **[S3 website](../s3/README.md)** — apenas para casos não produtivos.

[⬅️ Como fazer o deploy](README.md) · [🎨 Voltar ao Frontend](../README.md)
