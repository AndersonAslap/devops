# ⚖️ Microsserviços com NGINX como API Gateway — Quando usar, quando não usar e trade-offs

> **Veredito:** um API Gateway **gratuito, rápido e totalmente sob seu controle**, ótimo para **poucos a dezenas de serviços** em infraestrutura própria ou quando gateways gerenciados não atendem. Conforme o número de serviços, times e regras cresce, a **configuração manual** vira gargalo — e soluções como **Kong** (construído sobre NGINX), **API Gateway gerenciado** ou **Gateway API/Ingress no Kubernetes** passam a compensar.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | Microsserviços em VMs/Docker hosts, on-prem, equipes que dominam NGINX, necessidade de alta performance e baixo custo |
| **Evite se** | Muitos times alterando rotas, necessidade de portal de desenvolvedor/chaves de API/monetização, ambiente totalmente gerenciado |
| **Complexidade operacional** | 🟧🟧🟧⬜⬜ (3/5) |
| **Custo** | Software gratuito + 2 nós de gateway |
| **Latência adicionada** | ~1 ms (sem `auth_request`) |

---

## ✅ Quando usar

1. **Infraestrutura própria** sem API Gateway gerenciado.
2. **Performance e custo** — milhares de requisições por segundo com recursos mínimos, sem cobrança por requisição.
3. **Necessidades de roteamento específicas** — canary por usuário, roteamento por cabeçalho/cookie, reescritas complexas.
4. **Poucos serviços e poucas mudanças de rota** — a configuração continua legível.
5. **Já há NGINX na empresa** e conhecimento para mantê-lo.

## ❌ Quando NÃO usar

1. **Dezenas de times mudando rotas** — um arquivo central vira gargalo e fonte de conflitos (*self-service* exige Kong/Gateway API).
2. **Gestão de APIs como produto** — portal, chaves por cliente, planos, cotas, monetização: use um API Management (Kong, Apigee, API Gateway AWS).
3. **Nuvem com API Gateway gerenciado atendendo** — menos coisa para operar (TLS, escala, WAF, autorizadores JWT prontos).
4. **Kubernetes** — use o Ingress/Gateway API (ingress-nginx, Envoy Gateway, Istio) em vez de um NGINX externo configurado à mão.
5. **Validação de JWT sem módulos extras** — o NGINX OSS não valida JWT nativamente.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Custo zero de licença, sem cobrança por requisição | Operar HA, TLS, upgrades e configuração |
| Latência mínima e altíssima vazão | JWT, health check ativo e API dinâmica exigem módulos/Plus |
| Controle total do roteamento | Configuração centralizada pode virar gargalo organizacional |
| Portável para qualquer ambiente | Sem portal de desenvolvedor, chaves e planos prontos |
| Mesmo componente para estáticos, cache e proxy | Upstreams estáticos sem integração com descoberta (precisa de consul-template) |

### NGINX × Kong × API Gateway (AWS)

| Critério | NGINX OSS | Kong (OSS/Enterprise) | Amazon API Gateway |
|---|:-:|:-:|:-:|
| Base | NGINX | NGINX/OpenResty + Lua | Gerenciado |
| Configuração | Arquivos | Declarativa/Admin API/CRDs | Console/IaC |
| Autenticação JWT/OAuth | Módulos extras | ✅ plugins | ✅ autorizadores |
| Rate limit por consumidor | Manual | ✅ | ✅ planos de uso |
| Portal/chaves de API | ❌ | Enterprise | ✅ (REST API) |
| Operação | Você | Você (ou Konnect) | AWS |
| Custo | Grátis | Grátis/licença | Por requisição |

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 3/5 | `██████░░░░` |
| Performance | 5/5 | `██████████` |
| Recursos de API Management | 2/5 | `████░░░░░░` |
| Escalabilidade organizacional (muitos times) | 2/5 | `████░░░░░░` |
| Portabilidade | 5/5 | `██████████` |
| Custo | 5/5 | `██████████` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Recursos de API Management x Esforco operacional
    x-axis Pouco esforco --> Muito esforco
    y-axis Poucos recursos --> Muitos recursos
    quadrant-1 Completo mas trabalhoso
    quadrant-2 Ideal
    quadrant-3 Simples e basico
    quadrant-4 Evitar
    NGINX OSS: [0.6, 0.3]
    Kong: [0.65, 0.78]
    API Gateway AWS: [0.12, 0.72]
    Gateway API K8s: [0.55, 0.55]
    NGINX Plus: [0.5, 0.5]
```

---

## 💰 Custo de referência

| Cenário | Aproximado/mês |
|---|---|
| 2 VMs pequenas de gateway (NGINX OSS) | US$ 20–60 |
| Amazon API Gateway HTTP API com 50 M requisições | ≈ US$ 50 |
| Amazon API Gateway REST API com 50 M requisições | ≈ US$ 175 |
| Kong Enterprise / NGINX Plus | Licenciamento anual |

> Em volumes muito altos (bilhões de requisições), um gateway próprio pode sair **muito** mais barato que um gerenciado cobrado por requisição.

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Pull requests de rotas de vários times conflitando | Kong declarativo por time, ou Gateway API (`HTTPRoute` por namespace) |
| Precisa de chaves de API/planos para clientes externos | API Management (Kong, Apigee, API Gateway) |
| Migração para Kubernetes | [Microsserviços no EKS](../eks/README.md) com Gateway API |
| Necessidade de mTLS e políticas entre serviços | Service mesh |

## 🔁 Alternativas

- **Kong** — gateway sobre NGINX com plugins (auth, rate limit, transformações).
- **Envoy Gateway / Istio Gateway** — no Kubernetes.
- **Traefik** — descoberta automática em Docker/Kubernetes.
- **Amazon API Gateway** — [microsserviços em ECS](../container-gerenciado/README.md) e [serverless](../serverless/README.md).

[⬅️ Como fazer o deploy](README.md) · [🧩 Voltar aos Microsserviços](../README.md)
