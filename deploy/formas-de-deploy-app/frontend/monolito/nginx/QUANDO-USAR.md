# ⚖️ Frontend servido pelo NGINX — Quando usar, quando não usar e trade-offs

> **Veredito:** se você **precisa de um servidor** (on-prem, VM, EC2, container, ou SSR com proxy), o NGINX é a escolha certa para entregar o frontend: rápido, maduro e altamente configurável. Se o frontend é **estático e você está na nuvem**, uma CDN gerenciada ([CloudFront + S3](../cloudfront/README.md)) entrega mais (performance global, zero servidor) por menos.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | On-premises, VMs/EC2/containers, mesma origem para frontend + API, proxy na frente de SSR, regras HTTP específicas |
| **Evite se** | SPA estática na nuvem pública sem requisitos especiais (CDN é melhor); não há quem mantenha servidores |
| **Complexidade operacional** | 🟧🟧🟧⬜⬜ (3/5) — a configuração é simples; o servidor é que dá trabalho |
| **Custo** | Software gratuito; custo do servidor |
| **Tempo até o 1º deploy** | 1–2 horas |

---

## ✅ Quando usar

1. **Ambiente sem CDN/serviços gerenciados** — on-prem, rede interna, nuvens IaaS simples.
2. **Aplicações internas** (intranet, backoffice) acessadas pela rede corporativa.
3. **Frontend + API na mesma origem** com regras de proxy, reescritas e cabeçalhos sob controle total.
4. **Na frente de um servidor SSR** (Next.js, Nuxt) para servir `/_next/static` do disco, TLS, compressão e *buffering*.
5. **Dentro de uma imagem Docker** (`nginx:alpine`) — a forma padrão de containerizar uma SPA.
6. **Requisitos específicos** — autenticação básica em staging, bloqueio por IP, CSP diferente por rota.

## ❌ Quando NÃO usar

1. **SPA pública na AWS/GCP/Azure** — CloudFront/Cloud CDN entregam global, sem servidor, mais barato.
2. **Usuários no mundo inteiro** — um NGINX em uma região tem latência alta para quem está longe (precisa de CDN de qualquer forma).
3. **Time sem quem cuide de TLS, patches e disponibilidade** do servidor.
4. **Escala muito variável** — um servidor único é um ponto único de falha; vários exigem LB.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Controle total de cache, cabeçalhos, rotas e proxy | Servidor para administrar (SO, TLS, disponibilidade) |
| Mesma origem para SPA e API sem CDN | Sem distribuição global (latência regional) |
| Altíssima performance em hardware modesto | Escalar exige mais servidores + balanceador |
| Portável (VM, EC2, container, Kubernetes) | Configuração com pegadinhas (`add_header`, `proxy_pass`, `try_files`) |
| Funciona em redes isoladas | Proteção DDoS/WAF por sua conta |

### NGINX × CloudFront para um frontend estático

| Critério | NGINX (1 servidor) | CloudFront + S3 |
|---|:-:|:-:|
| Latência global | 🔴 | 🟢 |
| Alta disponibilidade | 🔴 (precisa montar) | 🟢 |
| Custo | 🟡 servidor 24×7 | 🟢 free tier |
| Regras/proxy | 🟢 | 🟡 |
| Rede interna/on-prem | 🟢 | 🔴 |
| Operação | 🔴 | 🟢 |

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Flexibilidade | 5/5 | `██████████` |
| Performance (por servidor) | 5/5 | `██████████` |
| Performance global | 2/5 | `████░░░░░░` |
| Simplicidade de operação | 3/5 | `██████░░░░` |
| Portabilidade | 5/5 | `██████████` |
| Custo | 4/5 | `████████░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Controle x Alcance global
    x-axis Alcance regional --> Alcance global
    y-axis Pouco controle --> Muito controle
    quadrant-1 Global e controlavel
    quadrant-2 Controle local
    quadrant-3 Simples local
    quadrant-4 Global gerenciado
    NGINX em VM: [0.15, 0.9]
    NGINX + CDN: [0.85, 0.85]
    CloudFront + S3: [0.92, 0.5]
    S3 website: [0.2, 0.15]
```

---

## 💰 Custo de referência

| Cenário | Aproximado/mês |
|---|---|
| VPS 1–2 vCPU (DigitalOcean, Hetzner, Lightsail) com NGINX | US$ 5–15 |
| EC2 t4g.small com NGINX | ≈ US$ 12 + transferência |
| Container `nginx:alpine` em host compartilhado | Marginal |

> Transferência de dados da nuvem para a internet costuma ser o custo dominante em sites com muito tráfego — e é onde uma CDN com free tier ajuda.

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Usuários em várias regiões reclamando de lentidão | [CloudFront](../cloudfront/README.md) na frente (ou no lugar) |
| Servidor caiu e derrubou o site | 2+ servidores + LB ([EC2](../ec2/README.md)) ou CDN |
| Ambientes diferentes "funcionando diferente" | [Containers](../containers/README.md) com a mesma imagem |

## 🔁 Alternativas

- **Caddy** — HTTPS automático e configuração mínima.
- **Apache httpd** — comum em ambientes legados.
- **[CloudFront + S3](../cloudfront/README.md)** — sem servidor.

[⬅️ Como fazer o deploy](README.md) · [🎨 Voltar ao Frontend](../README.md)
