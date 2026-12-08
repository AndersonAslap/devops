# ⚖️ Frontend no S3 — Quando usar, quando não usar e trade-offs

> **Veredito:** perfeito para **protótipos, ambientes internos, previews e sites sem dados sensíveis** onde HTTP basta. Para **produção com usuários reais**, o S3 deve ser a **origem privada** de um [CloudFront](../cloudfront/QUANDO-USAR.md) — não o servidor público.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | Protótipos, demos, documentação interna, previews por branch, laboratórios/estudo |
| **Evite se** | Produção pública (precisa de HTTPS), SEO, usuários globais, SSR |
| **Complexidade operacional** | 🟩⬜⬜⬜⬜ (1/5) |
| **Custo típico** | Centavos a poucos dólares por mês |
| **Tempo até o 1º deploy** | Minutos |

---

## ✅ Quando usar

1. **Prova de conceito / MVP interno** — publicar em minutos sem nenhum servidor.
2. **Ambientes de preview** — um prefixo ou bucket por *pull request*, apagado ao fechar o PR.
3. **Sites estáticos sem login nem dados sensíveis**, acessados por poucos usuários.
4. **Redirecionamentos simples** de domínio (bucket com `RedirectAllRequestsTo`).
5. **Como origem** de uma CDN (nesse caso, **sem** website hosting e com bucket **privado**).

## ❌ Quando NÃO usar

1. **Produção pública** — sem HTTPS o navegador marca "Não seguro", cookies `Secure` não funcionam e há risco de adulteração em trânsito.
2. **SEO e monitoramento** — rotas da SPA respondem **404** (via ErrorDocument), confundindo buscadores e alertas.
3. **Usuários distantes da região** — sem CDN, cada arquivo viaja da região do bucket.
4. **SSR / páginas dinâmicas** — S3 só entrega arquivos.
5. **Cabeçalhos de segurança** (CSP, HSTS) — o website endpoint não permite configurá-los.
6. **Políticas corporativas que proíbem buckets públicos.**

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Simplicidade extrema | Só HTTP no website endpoint |
| Custo ínfimo, sem servidor | Bucket precisa ser público |
| Durabilidade e disponibilidade do S3 | Sem CDN: latência maior longe da região |
| Deploy = `aws s3 sync` | SPA fallback retorna 404 |
| Versionamento para rollback | Sem cabeçalhos customizados, sem WAF |

```mermaid
flowchart LR
    S3["🪣 S3 website<br/>simples · barato · HTTP"] -->|"precisa de HTTPS,<br/>performance, segurança"| CF["🌍 CloudFront + S3 privado"]
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade | 5/5 | `██████████` |
| Custo | 5/5 | `██████████` |
| Segurança (HTTPS, headers) | 1/5 | `██░░░░░░░░` |
| Performance global | 2/5 | `████░░░░░░` |
| Suporte a SPA (rotas) | 3/5 | `██████░░░░` |
| SSR | 0/5 | `░░░░░░░░░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Prontidao para producao x Simplicidade
    x-axis Complexo --> Simples
    y-axis Pouco pronto --> Pronto para producao
    quadrant-1 Ideal
    quadrant-2 Robusto mas trabalhoso
    quadrant-3 Evitar
    quadrant-4 Simples mas limitado
    S3 website: [0.95, 0.2]
    CloudFront + S3: [0.75, 0.92]
    NGINX em VM: [0.35, 0.65]
    EC2 + ALB: [0.25, 0.75]
    Fargate SSR: [0.5, 0.8]
```

---

## 💰 Custo de referência (us-east-1, ordem de grandeza)

| Item | Preço aproximado |
|---|---|
| Armazenamento S3 Standard | US$ 0,023 por GB/mês |
| Requisições GET | US$ 0,0004 por 1.000 |
| Transferência para a internet | ≈ US$ 0,09 por GB (após o primeiro 100 GB/mês gratuito da conta) |

**Exemplo:** site de 20 MB, 50 mil visitas/mês, ~2 MB por visita → 100 GB de saída. Dentro do free tier de transferência: **≈ US$ 0,50/mês** (requisições + armazenamento).

> 💡 Curiosidade: com CloudFront na frente, a transferência S3 → CloudFront é **gratuita** e o CloudFront tem free tier de 1 TB/mês — em muitos casos **fica mais barato** que servir direto do S3.

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Usuários reais / domínio público | [CloudFront + S3](../cloudfront/README.md) |
| Precisa de SSR | [Container gerenciado](../container-gerenciado/README.md) |
| Precisa de proxy para a API na mesma origem | [CloudFront com behavior /api](../cloudfront/README.md) ou [NGINX](../nginx/README.md) |

## 🔁 Alternativas

- **[CloudFront + S3](../cloudfront/README.md)** — o padrão para produção.
- **AWS Amplify Hosting** — CI/CD + CDN + previews prontos para SPA/SSR.
- **Netlify, Vercel, Cloudflare Pages, GitHub Pages** — alternativas fora da AWS com HTTPS incluso.

[⬅️ Como fazer o deploy](README.md) · [🎨 Voltar ao Frontend](../README.md)
