# ⚖️ Monolito atrás do NGINX — Quando usar, quando não usar e trade-offs

> **Veredito:** se você roda o monolito em **servidor próprio (VM, EC2, bare metal)**, colocar o NGINX na frente é praticamente **obrigatório** — é barato, maduro e resolve TLS, estáticos, limites e balanceamento local. Ele **não substitui** um load balancer gerenciado quando você precisa de alta disponibilidade entre servidores sem operar nada, e é **redundante** em plataformas que já trazem um proxy (ALB, API Gateway, App Runner, Cloud Run).

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | VMs/EC2/bare metal, VPS, on-premises, quando se quer um único servidor robusto e barato |
| **Evite se** | Já usa Lambda/App Runner/Cloud Run, ou um ALB já faz tudo o que você precisa |
| **Complexidade operacional** | 🟧🟧🟧⬜⬜ (3/5) — config simples, mas o servidor é seu |
| **Custo** | Software gratuito (NGINX OSS); custo é o do servidor |
| **Tempo até o 1º deploy** | Horas |

---

## ✅ Quando usar

1. **Monolito em VM, EC2 ou bare metal** — TLS, gzip, estáticos e *buffering* de clientes lentos melhoram muito a eficiência da aplicação.
2. **Várias instâncias da app no mesmo servidor** (multi-processo) — o `upstream` balanceia entre elas e permite deploy rolling local.
3. **Orçamento enxuto** — um VPS de US$ 5–20/mês com NGINX + app atende muitos produtos pequenos e médios.
4. **Necessidade de regras HTTP finas**: reescritas, bloqueios por IP, *rate limit*, cache de respostas, página de manutenção.
5. **Ambiente on-premises** sem load balancer gerenciado.
6. **Atrás de um ALB**, quando você quer **servir estáticos/cache** localmente ou precisa de regras que o ALB não oferece.

## ❌ Quando NÃO usar

1. **Plataformas que já incluem proxy/LB** — Lambda + API Gateway, App Runner, Cloud Run: um NGINX extra só adiciona latência e manutenção.
2. **ECS/EKS com ALB fazendo TLS e roteamento** — NGINX como *sidecar* raramente compensa (exceto casos específicos como PHP-FPM).
3. **Você precisa de HA entre servidores e não quer operar** — NGINX em um único servidor é **ponto único de falha**; um ALB gerenciado resolve isso pronto.
4. **Ninguém do time domina a configuração** — erros de proxy (headers, timeouts, buffers) geram bugs difíceis de diagnosticar.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Altíssima performance com pouca memória | Mais um componente para configurar, atualizar e monitorar |
| TLS, HTTP/2, gzip, estáticos e cache "de graça" | Ponto único de falha se for um servidor só |
| Controle fino de roteamento, limites e segurança | Configuração em arquivo — erros só aparecem no `nginx -t`/runtime |
| Reload sem derrubar conexões (deploy sem downtime) | Health checks ativos só na versão comercial (NGINX Plus); no OSS são passivos (`max_fails`) |
| Portável: roda em qualquer Linux, container ou Kubernetes | Escala horizontal exige outro nível (DNS, VIP, LB) |
| Comunidade e documentação enormes | Certificados e renovação são sua responsabilidade (sem ACM) |

### NGINX × ALB (AWS) para um monolito

| Critério | NGINX no servidor | ALB |
|---|---|---|
| Custo | Grátis (usa o servidor) | ~US$ 20+/mês |
| Alta disponibilidade própria | ❌ (precisa montar) | ✅ multi-AZ |
| Certificado | Let's Encrypt (você renova) | ACM (automático) |
| Estáticos e cache | ✅ | ❌ |
| Regras avançadas (rewrite, Lua, auth_request) | ✅ | Limitado |
| Health checks ativos | Só no NGINX Plus | ✅ |
| Integração com Auto Scaling | ❌ | ✅ |

> 💡 Combinação comum na AWS: **ALB (TLS + HA + Auto Scaling) → NGINX em cada instância (estáticos, cache, regras) → app**.

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 3/5 | `██████░░░░` |
| Performance | 5/5 | `██████████` |
| Flexibilidade de regras HTTP | 5/5 | `██████████` |
| Alta disponibilidade pronta | 1/5 | `██░░░░░░░░` |
| Portabilidade | 5/5 | `██████████` |
| Custo | 5/5 | `██████████` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Flexibilidade HTTP x Esforco para ter HA
    x-axis Pouco esforco para HA --> Muito esforco para HA
    y-axis Pouca flexibilidade --> Muita flexibilidade
    quadrant-1 Poderoso mas trabalhoso
    quadrant-2 Ideal
    quadrant-3 Simples e gerenciado
    quadrant-4 Evitar
    NGINX unico: [0.8, 0.9]
    NGINX + Keepalived: [0.65, 0.88]
    ALB: [0.1, 0.45]
    ALB + NGINX: [0.35, 0.85]
    API Gateway: [0.08, 0.55]
```

---

## 💰 Custo de referência

| Cenário | Custo mensal aproximado |
|---|---|
| VPS 2 vCPU/4 GB (Hetzner, DigitalOcean, Lightsail) com NGINX + app | US$ 5–25 |
| EC2 t4g.medium com NGINX + app (sem ALB) | ≈ US$ 25 |
| 2 EC2 + ALB + NGINX em cada | ≈ US$ 70+ |
| NGINX Plus (suporte + recursos comerciais) | Licença anual por instância |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Um servidor não aguenta mais / queda do servidor derruba tudo | 2+ servidores com [NGINX + Keepalived](../../distribuido/nginx/README.md) ou [EC2 + ALB](../ec2/README.md) |
| Time perde tempo com certificados e configuração | ALB + ACM, ou [container gerenciado](../container-gerenciado/README.md) |
| Precisa de roteamento por serviço e autenticação central | [NGINX como API Gateway](../../microsservicos/nginx/README.md) |

## 🔁 Alternativas

- **Caddy** — HTTPS automático por padrão, configuração mínima.
- **Traefik** — descoberta automática de containers (Docker/Kubernetes).
- **HAProxy** — balanceador TCP/HTTP extremamente robusto, health checks ativos no OSS.
- **Envoy** — proxy moderno, base de service meshes.
- **ALB / API Gateway** — gerenciados na AWS.

[⬅️ Como fazer o deploy](README.md) · [🧱 Voltar ao Monolito](../README.md)
