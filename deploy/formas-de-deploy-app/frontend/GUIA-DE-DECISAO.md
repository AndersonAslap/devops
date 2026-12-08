# 🧭 Guia de Decisão — Deploy de Frontend

> Para frontend, a decisão gira em torno de **uma pergunta principal**: *o build gera apenas arquivos estáticos (SPA/SSG) ou precisa de um servidor (SSR)?* Em seguida: **onde estão os usuários**, **quais restrições de infraestrutura existem** e **quem vai operar**.

![Mapa de deploy de frontend](monolito/mapa-de-deploy.svg)

---

## Árvore de decisão

```mermaid
flowchart TD
    A{O build gera só<br/>arquivos estáticos?} -->|Sim · SPA/SSG| B{Pode usar nuvem<br/>pública com CDN?}
    B -->|Sim| C{É produção com<br/>usuários reais?}
    C -->|Sim| CF[🌍 CloudFront + S3 ⭐]
    C -->|Não: protótipo, preview| S3[🪣 S3 website]
    B -->|Não: on-prem / intranet| NG[🟩 NGINX em 🗄️ VM<br/>ou 🐳 container]
    A -->|Não · SSR/ISR| D{Quer administrar<br/>servidores?}
    D -->|Não| CG[📦 Container gerenciado<br/>+ CloudFront ⭐]
    D -->|Sim| E{Usa containers<br/>na empresa?}
    E -->|Sim| CT[🐳 Containers<br/>Compose/Kubernetes]
    E -->|Não| F{Está na AWS?}
    F -->|Sim| EC[🖥️ EC2 + ALB<br/>+ CloudFront]
    F -->|Não| VM[🗄️ VM + NGINX]
```

## Matriz de adequação

| Opção | SPA/SSG | SSR | Usuários globais | On-prem | Esforço | Custo típico | Docs |
|---|:-:|:-:|:-:|:-:|:-:|---|---|
| 🪣 S3 website | ✅ (sem HTTPS) | ❌ | ❌ | ❌ | 🟢 | centavos | [como](monolito/s3/README.md) · [quando](monolito/s3/QUANDO-USAR.md) |
| 🌍 CloudFront + S3 | ⭐ | ⚠️ (cache na frente) | ⭐ | ❌ | 🟢 | US$ 0–20 | [como](monolito/cloudfront/README.md) · [quando](monolito/cloudfront/QUANDO-USAR.md) |
| 🟩 NGINX | ✅ | ✅ (proxy) | ❌ (sem CDN) | ⭐ | 🟡 | servidor | [como](monolito/nginx/README.md) · [quando](monolito/nginx/QUANDO-USAR.md) |
| 🗄️ VM | ✅ | ✅ | ❌ | ⭐ | 🟡 | US$ 5–20 | [como](monolito/vm/README.md) · [quando](monolito/vm/QUANDO-USAR.md) |
| 🖥️ EC2 | ⚠️ caro | ✅ | ⚠️ (com CloudFront) | ❌ | 🔴 | US$ 45+ | [como](monolito/ec2/README.md) · [quando](monolito/ec2/QUANDO-USAR.md) |
| 🐳 Containers | ⚠️ | ✅ | ❌ (sem CDN) | ✅ | 🟡 | host | [como](monolito/containers/README.md) · [quando](monolito/containers/QUANDO-USAR.md) |
| 📦 Container gerenciado | ⚠️ caro | ⭐ | ✅ (com CloudFront) | ❌ | 🟢 | US$ 50+ | [como](monolito/container-gerenciado/README.md) · [quando](monolito/container-gerenciado/QUANDO-USAR.md) |

⭐ recomendado · ✅ adequado · ⚠️ possível, mas há opção melhor · ❌ não indicado

## Mapa geral

```mermaid
quadrantChart
    title Esforco operacional x Performance global
    x-axis Pouco esforco --> Muito esforco
    y-axis Performance regional --> Performance global
    quadrant-1 Global com esforco
    quadrant-2 Ideal
    quadrant-3 Simples e regional
    quadrant-4 Evitar
    CloudFront + S3: [0.12, 0.92]
    Fargate SSR + CloudFront: [0.38, 0.8]
    EC2 + ALB + CloudFront: [0.7, 0.75]
    S3 website: [0.05, 0.25]
    NGINX em VM: [0.6, 0.2]
    Docker Compose: [0.5, 0.22]
```

## Checklist universal de um bom deploy de frontend

- [ ] HTTPS em todo lugar (HTTP → HTTPS, HSTS)
- [ ] `index.html` com `no-cache`; assets com hash e `Cache-Control: immutable`
- [ ] Ordem de publicação: **assets primeiro, HTML por último**
- [ ] Assets das versões anteriores preservados por alguns dias
- [ ] Fallback de rotas da SPA retornando **200** (não 404)
- [ ] Configuração por ambiente em runtime (`config.json`) quando possível
- [ ] Cabeçalhos de segurança (CSP, nosniff, frame-ancestors, Referrer-Policy)
- [ ] Rollback em segundos (versionamento, symlink, alias ou release anterior)
- [ ] Monitoração real de usuários (Web Vitals, erros de JS)

⬅️ [Voltar ao README principal](../README.md)
