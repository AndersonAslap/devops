# ⚖️ Frontend em EC2 — Quando usar, quando não usar e trade-offs

> **Veredito:** para **SPA estática**, EC2 é quase sempre **a escolha errada** na AWS — mais caro, mais lento e mais trabalhoso que [CloudFront + S3](../cloudfront/README.md). Faz sentido para **SSR** quando a organização **não usa containers**, quando o frontend depende de **software no servidor**, ou quando já existe uma esteira madura de EC2.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | SSR (Next.js/Nuxt) sem containers; frontends acoplados a processos no servidor; empresas com padrão EC2 |
| **Evite se** | SPA/SSG estática (use CDN); time pequeno sem automação de EC2 |
| **Complexidade operacional** | 🟧🟧🟧⬜⬜ (3/5) |
| **Custo base mínimo (HA)** | ~US$ 50–60/mês (2× t4g.small + ALB) |
| **Tempo até o 1º deploy** | 1–2 dias |

---

## ✅ Quando usar

1. **SSR com tráfego estável** e preferência por servidores (sem Docker).
2. **Frontend + BFF no mesmo processo** (Node.js com rotas de API próprias) que precisa de rede privada.
3. **Requisitos de servidor** — bibliotecas nativas, geração de PDFs/imagens no servidor, agentes obrigatórios.
4. **Empresa com padrão EC2** (AMIs aprovadas, CodeDeploy, auditoria) e sem plataforma de containers.
5. **Migração lift-and-shift** de um frontend que hoje roda em servidor físico/VM.

## ❌ Quando NÃO usar

1. **SPA/SSG estática** — você paga instâncias 24×7 para servir arquivos que o S3+CloudFront entrega por centavos.
2. **Usuários globais** sem CDN — latência regional.
3. **Time sem automação** — patches, AMIs e ASG para "servir HTML" é desperdício.
4. **SSR com tráfego muito variável** — [container gerenciado](../container-gerenciado/README.md) escala mais rápido.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Controle total do servidor | Operação de SO, AMIs, ASG |
| Suporta SPA e SSR | Custo fixo de instâncias + ALB |
| Integração com rede privada (BFF, APIs internas) | Assets inconsistentes durante rolling (requer cuidado) |
| Sem containers | Escala em minutos |
| Ferramentas AWS maduras (CodeDeploy) | Sem distribuição global sem CloudFront |

```mermaid
flowchart TB
    Q{Que tipo de frontend?}
    Q -->|SPA/SSG estático| A["❌ EC2 é exagero<br/>→ CloudFront + S3"]
    Q -->|SSR| B{Usa containers?}
    B -->|Sim| C["→ Container gerenciado"]
    B -->|Não| D["✅ EC2 + ALB (+ CloudFront)"]
```

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 2/5 | `████░░░░░░` |
| Custo para SPA | 1/5 | `██░░░░░░░░` |
| Custo para SSR estável | 4/5 | `████████░░` |
| Disponibilidade (ASG multi-AZ) | 4/5 | `████████░░` |
| Performance global (sem CDN) | 2/5 | `████░░░░░░` |
| Controle | 5/5 | `██████████` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Adequacao para SSR x Adequacao para SPA
    x-axis Ruim para SPA --> Otimo para SPA
    y-axis Ruim para SSR --> Otimo para SSR
    quadrant-1 Versatil
    quadrant-2 Especialista em SSR
    quadrant-3 Evitar
    quadrant-4 Especialista em estatico
    EC2 + ALB: [0.35, 0.78]
    Fargate SSR: [0.3, 0.88]
    CloudFront + S3: [0.95, 0.2]
    S3 website: [0.6, 0.05]
    NGINX em VM: [0.55, 0.65]
```

---

## 💰 Custo de referência (ordem de grandeza, us-east-1)

| Item | SPA | SSR |
|---|---|---|
| Instâncias | 2× t4g.small ≈ US$ 25 | 2× t4g.medium ≈ US$ 50 |
| ALB | ≈ US$ 20 | ≈ US$ 25 |
| Transferência | por GB | por GB |
| **Total** | **≈ US$ 45+** (vs ~US$ 1–10 com CloudFront+S3) | **≈ US$ 75+** |

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| É uma SPA estática | [CloudFront + S3](../cloudfront/README.md) |
| Deploys lentos e manutenção de AMIs pesando | [Container gerenciado](../container-gerenciado/README.md) |
| Usuários em várias regiões | CloudFront na frente do ALB |

## 🔁 Alternativas

- **[Container gerenciado](../container-gerenciado/README.md)** — SSR sem servidores.
- **AWS Amplify Hosting** — SSR gerenciado para Next.js.
- **Elastic Beanstalk (Node.js)** — EC2 + ALB empacotados.

[⬅️ Como fazer o deploy](README.md) · [🎨 Voltar ao Frontend](../README.md)
