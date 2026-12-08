# ⚖️ Distribuído com NGINX como Load Balancer — Quando usar, quando não usar e trade-offs

> **Veredito:** é a forma clássica e **barata** de distribuir uma API entre servidores **que você controla** (on-prem, VPS, bare metal). Em **nuvem pública**, um load balancer gerenciado (ALB/NLB) costuma ser melhor para a camada de borda — o NGINX continua útil **atrás** dele, em cada servidor.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | On-premises, provedores sem LB gerenciado, VPS/bare metal, necessidade de regras HTTP avançadas na borda |
| **Evite se** | Está na AWS/Azure/GCP e um ALB/NLB atende; não há quem opere VRRP, certificados e upgrades |
| **Complexidade operacional** | 🟧🟧🟧🟧⬜ (3,5/5) |
| **Custo** | Software gratuito + 2 VMs pequenas para os LBs |
| **Failover do LB** | ~2–3 s (VRRP) |

---

## ✅ Quando usar

1. **Infraestrutura própria** sem balanceador gerenciado — NGINX + Keepalived é o padrão de fato.
2. **Provedores de VPS/bare metal** baratos, onde LB gerenciado é limitado ou caro.
3. **Regras de borda sofisticadas** — reescritas, autenticação (`auth_request`), cache, *rate limit* por chave, roteamento por cabeçalho/cookie, Lua/njs.
4. **Volume alto** — NGINX atende dezenas de milhares de req/s por núcleo com hardware modesto.
5. **Padronização** com o restante da stack que já usa NGINX.

## ❌ Quando NÃO usar

1. **Na AWS com ALB disponível** — ALB é multi-AZ, integrado ao Auto Scaling, com TLS gerenciado (ACM) e health checks ativos, sem nada para operar.
2. **Necessidade de health check ativo sem NGINX Plus** — HAProxy (OSS) ou LB gerenciado fazem isso melhor.
3. **Escala automática de nós** — o upstream do NGINX OSS é estático; adicionar nós exige reconfigurar (ou DNS dinâmico/NGINX Plus/Consul-template).
4. **Time sem experiência** com VRRP, TLS e *tuning* de proxy.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Custo baixíssimo e performance altíssima | Operar o par de LBs (VRRP, upgrades, certificados) |
| Flexibilidade total de regras HTTP | Health checks apenas passivos no OSS |
| Portável (qualquer Linux/nuvem/on-prem) | Upstream estático: não acompanha autoscaling sozinho |
| Failover rápido do LB com VIP | VIP não funciona na maioria das nuvens públicas |
| Observabilidade detalhada (logs por upstream) | Mais um ponto onde erros de configuração derrubam tudo |

### NGINX × HAProxy × ALB na camada de borda

| Critério | NGINX OSS | HAProxy OSS | ALB (AWS) |
|---|:-:|:-:|:-:|
| Health check ativo | ❌ (Plus: ✅) | ✅ | ✅ |
| Servir estáticos / cache | ✅ | ❌ | ❌ |
| Regras L7 avançadas | ✅✅ | ✅ | ✅ (limitado) |
| HA pronta | ❌ (Keepalived) | ❌ (Keepalived) | ✅ |
| Integração com autoscaling | ❌ | Parcial (DNS/runtime API) | ✅ |
| Custo | Grátis | Grátis | ~US$ 20+/mês |

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 2/5 | `████░░░░░░` |
| Performance | 5/5 | `██████████` |
| Flexibilidade | 5/5 | `██████████` |
| Elasticidade | 2/5 | `████░░░░░░` |
| Portabilidade | 5/5 | `██████████` |
| Custo | 5/5 | `██████████` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Custo x Esforco operacional na camada de borda
    x-axis Pouco esforco --> Muito esforco
    y-axis Caro --> Barato
    quadrant-1 Barato e trabalhoso
    quadrant-2 Ideal
    quadrant-3 Caro e simples
    quadrant-4 Evitar
    NGINX + Keepalived: [0.72, 0.9]
    HAProxy + Keepalived: [0.7, 0.88]
    ALB: [0.12, 0.45]
    NLB + NGINX: [0.45, 0.6]
    NGINX Plus: [0.55, 0.3]
```

---

## 💰 Custo de referência

| Cenário | Aproximado/mês |
|---|---|
| 2 VPS de 2 vCPU para LBs (Hetzner/DigitalOcean) | US$ 10–40 |
| 2 EC2 t4g.small como LBs (sem VIP; com NLB ou EIP) | ≈ US$ 25 (+ NLB ~US$ 20) |
| NGINX Plus | Licença anual por instância |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Nós de API mudam com frequência (autoscaling) | LB gerenciado ([EC2 + ALB](../ec2/README.md)) ou Kubernetes Ingress |
| Necessidade de roteamento por serviço, auth central | [NGINX como API Gateway](../../microsservicos/nginx/README.md) |
| Operação dos LBs consumindo o time | ALB/NLB gerenciados |

## 🔁 Alternativas

- **HAProxy + Keepalived** — health checks ativos no OSS, excelente LB L4/L7.
- **NLB/ALB** (AWS), **Azure Load Balancer/Application Gateway**, **GCP Load Balancing**.
- **Traefik/Envoy** com descoberta dinâmica de serviços.

[⬅️ Como fazer o deploy](README.md) · [🔀 Voltar ao Distribuído](../README.md)
