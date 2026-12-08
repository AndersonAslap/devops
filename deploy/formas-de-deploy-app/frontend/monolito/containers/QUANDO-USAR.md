# ⚖️ Frontend em Containers — Quando usar, quando não usar e trade-offs

> **Veredito:** containers dão ao frontend um **artefato único, portável e reprodutível** — essencial para **SSR** e para empresas que já padronizaram tudo em Docker/Kubernetes. Para uma **SPA estática pura** na nuvem, containerizar costuma ser **complexidade desnecessária**: arquivos estáticos vão melhor em CDN.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | SSR (Next/Nuxt/Remix), empresas com plataforma de containers, ambientes on-prem, stack completa (front + API) num host |
| **Evite se** | SPA estática sem requisitos especiais na nuvem (CDN é melhor e mais barata) |
| **Complexidade operacional** | 🟧🟧🟧⬜⬜ (3/5) com Compose num host; menor em plataforma gerenciada |
| **Custo** | Host(s) + registry |
| **Tempo até o 1º deploy** | Horas |

---

## ✅ Quando usar

1. **SSR** — o servidor Node precisa rodar em algum lugar; a imagem é a forma mais portável de empacotá-lo.
2. **Padronização** — backend e frontend com o mesmo modelo de build, deploy, logs e segurança.
3. **"Funciona na minha máquina"** — o mesmo container no laptop, CI, homologação e produção.
4. **Kubernetes/ECS já existentes** — o frontend vira só mais um *workload*.
5. **On-prem/air-gapped** — imagem levada ao registry interno e executada sem dependências externas.
6. **Stack completa em um host** (front + API + proxy) para produtos pequenos ou ambientes de demonstração.

## ❌ Quando NÃO usar

1. **SPA estática na nuvem** — você estaria rodando um servidor 24×7 para entregar arquivos que uma CDN serve melhor.
2. **Público global sem CDN** — o container ainda está em uma região.
3. **Time sem familiaridade com Docker** e sem necessidade real de portabilidade.
4. **Host único sem orquestrador** em produção crítica — Compose não faz rolling update nem failover entre máquinas.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Artefato imutável e portável | Mais uma camada (Dockerfile, registry, scan) |
| Mesma imagem em todos os ambientes | Configuração em runtime precisa ser planejada (SPA) |
| Isolamento de dependências (versão do Node) | Host(s) para operar, ou plataforma gerenciada para pagar |
| Facilidade de rodar a stack inteira localmente | Compose sozinho não oferece HA multi-host |
| Caminho natural para ECS/EKS/Cloud Run | Imagens precisam de atualização de base (CVE) |

```mermaid
flowchart LR
    A["Docker Compose<br/>1 host"] -->|"+ HA multi-host"| B["Swarm / Nomad"]
    A -->|"+ sem servidor"| C["ECS Fargate / App Runner / Cloud Run"]
    A -->|"+ plataforma completa"| D["Kubernetes (EKS)"]
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Portabilidade | 5/5 | `██████████` |
| Reprodutibilidade | 5/5 | `██████████` |
| Suporte a SSR | 5/5 | `██████████` |
| Simplicidade (SPA estática) | 2/5 | `████░░░░░░` |
| Alta disponibilidade (Compose, 1 host) | 2/5 | `████░░░░░░` |
| Custo | 3/5 | `██████░░░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Portabilidade x Esforco operacional
    x-axis Pouco esforco --> Muito esforco
    y-axis Preso a plataforma --> Portavel
    quadrant-1 Portavel mas trabalhoso
    quadrant-2 Ideal
    quadrant-3 Simples e preso
    quadrant-4 Evitar
    Docker Compose: [0.55, 0.9]
    Kubernetes: [0.85, 0.92]
    ECS Fargate: [0.3, 0.55]
    CloudFront + S3: [0.15, 0.4]
    Amplify Hosting: [0.08, 0.2]
```

---

## 💰 Custo de referência

| Cenário | Aproximado/mês |
|---|---|
| 1 VPS (2 vCPU/4 GB) com Compose: front + API + Traefik | US$ 10–25 |
| Registry: GHCR (público grátis / privado com cota), ECR (US$ 0,10/GB-mês) | Centavos a poucos dólares |
| 2 hosts + LB para HA | US$ 40–80 |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Precisa de HA/rolling sem administrar hosts | [Container gerenciado](../container-gerenciado/README.md) |
| É uma SPA estática e o container só roda NGINX | [CloudFront + S3](../cloudfront/README.md) |
| Muitas aplicações em containers na empresa | Kubernetes/ECS como plataforma comum |

## 🔁 Alternativas

- **[Container gerenciado](../container-gerenciado/README.md)** — a mesma imagem, sem host.
- **Podman** — alternativa ao Docker sem daemon.
- **[CloudFront + S3](../cloudfront/README.md)** — para estáticos.

[⬅️ Como fazer o deploy](README.md) · [🎨 Voltar ao Frontend](../README.md)
