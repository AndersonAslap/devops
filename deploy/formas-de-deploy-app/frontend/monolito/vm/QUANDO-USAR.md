# ⚖️ Frontend em VM — Quando usar, quando não usar e trade-offs

> **Veredito:** simples, barato e universal — ótimo para **aplicações internas**, **on-premises**, **VPS de baixo custo** e quando o **backend já está na mesma VM**. Para frontends públicos com usuários espalhados, uma **CDN** (sozinha ou na frente da VM) entrega mais disponibilidade e performance.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | Intranet/backoffice, on-prem, projetos pequenos em VPS, frontend + backend no mesmo servidor, SSR simples |
| **Evite se** | Usuários globais, picos grandes de tráfego, exigência de alta disponibilidade sem querer operar LB |
| **Complexidade operacional** | 🟧🟧🟧⬜⬜ (3/5) |
| **Custo típico** | US$ 5–20/mês (VPS) |
| **Tempo até o 1º deploy** | 1–3 horas |

---

## ✅ Quando usar

1. **Aplicações internas** (rede corporativa/VPN) — sem necessidade de CDN pública.
2. **On-premises / soberania de dados** — tudo dentro do data center.
3. **Projetos pequenos e econômicos** — uma VPS com NGINX serve frontend e backend juntos.
4. **SSR simples** sem querer containers: Node + systemd + NGINX.
5. **Aprendizado** — entender HTTP, TLS, NGINX e Linux de ponta a ponta.

## ❌ Quando NÃO usar

1. **Público global** — latência alta para quem está longe da VM.
2. **Alta disponibilidade obrigatória** — uma VM é ponto único de falha; duas exigem LB e sincronização.
3. **Picos de tráfego** (campanhas, lançamentos) — capacidade fixa.
4. **Time sem disponibilidade para cuidar de servidor** (patches, TLS, disco).
5. **Site estático na nuvem pública** — [CloudFront + S3](../cloudfront/README.md) é mais barato, resiliente e sem manutenção.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Simplicidade conceitual ("é um servidor") | Patches, TLS, disco e monitoração por sua conta |
| Custo baixo e previsível | Ponto único de falha (com 1 VM) |
| Funciona em qualquer provedor/on-prem | Sem distribuição global |
| Controle total do NGINX e do SO | Escala manual e limitada |
| Rollback instantâneo com releases + symlink | Configuração pode divergir entre VMs (drift) |

```mermaid
flowchart LR
    V1["1 VM<br/>barato · simples<br/>❌ sem HA"] --> V2["2 VMs + LB<br/>HA<br/>➕ mais operação"] --> V3["VM(s) + CDN<br/>HA + global<br/>➕ cache a gerenciar"]
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 3/5 | `██████░░░░` |
| Custo | 5/5 | `██████████` |
| Disponibilidade (1 VM) | 2/5 | `████░░░░░░` |
| Performance global | 1/5 | `██░░░░░░░░` |
| Portabilidade | 5/5 | `██████████` |
| Suporte a SSR | 4/5 | `████████░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Custo mensal x Esforco operacional
    x-axis Pouco esforco --> Muito esforco
    y-axis Caro --> Barato
    quadrant-1 Barato mas trabalhoso
    quadrant-2 Ideal
    quadrant-3 Caro e simples
    quadrant-4 Evitar
    VM com NGINX: [0.6, 0.88]
    CloudFront + S3: [0.15, 0.85]
    EC2 + ALB + ASG: [0.75, 0.35]
    Fargate SSR: [0.4, 0.4]
    S3 website: [0.05, 0.95]
```

---

## 💰 Custo de referência

| Provedor (exemplo) | VM 1–2 vCPU / 2–4 GB | Observação |
|---|---|---|
| Hetzner / OVH | US$ 4–10 | Transferência generosa inclusa |
| DigitalOcean / Linode / Vultr | US$ 6–24 | Transferência inclusa (TB) |
| AWS Lightsail | US$ 5–20 | Pacote com transferência |
| Azure B1s / GCP e2-small | US$ 8–15 | + transferência de saída |
| On-prem | Custo marginal | Se já há virtualização |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Usuários de outras regiões/países | CDN na frente ou [CloudFront + S3](../cloudfront/README.md) |
| Indisponibilidade ao atualizar/reiniciar a VM | 2 VMs + LB, ou [EC2 + ALB](../ec2/README.md) |
| Diferenças entre ambientes | [Containers](../containers/README.md) |
| Time sem tempo para servidor | [Container gerenciado](../container-gerenciado/README.md) / CDN |

## 🔁 Alternativas

- **[CloudFront + S3](../cloudfront/README.md)** — sem servidor.
- **[Containers](../containers/README.md)** — mesma VM, artefato padronizado.
- **PaaS** (Render, Railway, Fly.io, Amplify) — "VM gerenciada" com deploy por git push.

[⬅️ Como fazer o deploy](README.md) · [🎨 Voltar ao Frontend](../README.md)
