# ⚖️ Monolito Serverless — Quando usar, quando não usar e trade-offs

> **Veredito:** imbatível para **tráfego baixo, irregular ou imprevisível** e para **times que não querem operar nada**: custo zero quando ocioso e escala automática. Torna-se caro e limitante com **tráfego alto e constante**, **requisições longas** ou **conexões persistentes**.

[⬅️ Como fazer o deploy](README.md)

---

## 🎯 Resumo em 30 segundos

| | |
|---|---|
| **Melhor para** | MVPs, APIs internas, backoffice, B2B com uso em horário comercial, produtos com picos imprevisíveis |
| **Evite se** | Alto volume constante, latência p99 muito baixa exigida, WebSockets/streams longos, processamento > 15 min |
| **Complexidade operacional** | 🟩⬜⬜⬜⬜ (1/5) |
| **Custo ocioso** | ≈ US$ 0 (você paga só o que usa) |
| **Tempo até o 1º deploy** | Minutos a horas |

---

## ✅ Quando usar

1. **Tráfego baixo ou intermitente** — uma API usada algumas horas por dia custa centavos.
2. **Picos imprevisíveis** — escala de 0 a centenas de ambientes em segundos, sem planejar capacidade.
3. **Time pequeno, foco total no produto** — sem servidores, sem patches, sem cluster, HA multi-AZ incluído.
4. **MVP / validação de produto** — do zero à produção em horas, custo quase nulo enquanto não há usuários.
5. **Ambientes de dev/QA/preview** — um stack por branch custa praticamente nada parado.
6. **Monolito "moderno" e enxuto** (Node, Python, Go) com inicialização rápida.

## ❌ Quando NÃO usar

1. **Tráfego alto e constante** (ex.: > ~50–100 req/s o dia inteiro) — o preço por requisição passa a superar containers/EC2.
2. **Latência p99 rigorosa** — cold starts geram caudas de latência (mitigável com Provisioned Concurrency, que custa como servidor).
3. **Requisições longas, WebSockets nativos, streaming de longa duração, uploads enormes** — limite de 29 s no API Gateway / 15 min no Lambda.
4. **Monolito pesado** (Spring/.NET grande, muitos MB de dependências) com inicialização lenta — sem SnapStart, cold start de vários segundos.
5. **Uso intenso de banco relacional com muitas conexões** sem RDS Proxy.
6. **Dependência de estado local** (cache em memória grande, arquivos temporários persistentes).
7. **Requisito de portabilidade total** — Lambda + API Gateway são proprietários.

---

## ⚖️ Trade-offs

| Você ganha ✅ | Você paga ❌ |
|---|---|
| Zero infraestrutura para operar | Limites rígidos: 15 min, 29 s no API Gateway, payload, `/tmp` |
| Custo proporcional ao uso; ocioso ≈ 0 | Custo por unidade alto em carga constante |
| Escala automática e alta disponibilidade embutidas | Cold start (cauda de latência) |
| Deploy canário com rollback nativo (alias) | *Lock-in* (eventos, IAM, API Gateway) |
| Segurança: microVM por ambiente, IAM por função | Depuração local e observabilidade diferentes do usual |
| Ótimo para ambientes efêmeros | Conexões a bancos relacionais exigem cuidado |

### O ponto de virada de custo

```mermaid
xychart-beta
    title "Custo mensal x requisições/s constantes (ilustrativo)"
    x-axis "req/s médias" [1, 5, 10, 25, 50, 100, 200]
    y-axis "US$ / mês" 0 --> 1400
    line [5, 30, 65, 160, 325, 650, 1300]
    line [80, 80, 80, 110, 160, 250, 420]
```

<sub>Linha 1 (sobe rápido): Lambda + API Gateway, ~200 ms/req, 512 MB. Linha 2 (degraus): ECS Fargate com ALB e autoscaling. Valores apenas ilustrativos para mostrar a **forma** das curvas — faça a conta com seus números.</sub>

---

## 📊 Avaliação por critério

| Critério | Nota | |
|---|:-:|---|
| Simplicidade de operação | 5/5 | `██████████` |
| Velocidade de deploy | 5/5 | `██████████` |
| Elasticidade | 5/5 | `██████████` |
| Controle do ambiente | 1/5 | `██░░░░░░░░` |
| Portabilidade | 1/5 | `██░░░░░░░░` |
| Custo em carga baixa | 5/5 | `██████████` |
| Custo em carga alta e constante | 2/5 | `████░░░░░░` |
| Latência previsível | 3/5 | `██████░░░░` |

## 🗺️ Onde fica no mapa

```mermaid
quadrantChart
    title Custo ocioso x Custo em carga alta
    x-axis Custo ocioso baixo --> Custo ocioso alto
    y-axis Custo em carga alta baixo --> Custo em carga alta alto
    quadrant-1 Caro sempre
    quadrant-2 Bom para picos raros
    quadrant-3 Ideal
    quadrant-4 Bom para carga estavel
    Lambda: [0.05, 0.85]
    ECS Fargate: [0.45, 0.5]
    EC2 com Savings Plans: [0.6, 0.2]
    EKS: [0.8, 0.3]
```

---

## 💰 Custo de referência (us-east-1, ordem de grandeza)

| Item | Preço aproximado |
|---|---|
| Lambda — requisições | US$ 0,20 por milhão |
| Lambda — duração (ARM) | ≈ US$ 0,0000133 por GB-s |
| API Gateway HTTP API | ≈ US$ 1,00 por milhão de requisições |
| Free tier Lambda | 1 milhão de requisições + 400.000 GB-s/mês |

**Exemplo:** 3 milhões de requisições/mês, 150 ms, 512 MB (ARM) → duração ≈ 3M × 0,15 s × 0,5 GB = 225.000 GB-s (dentro do free tier) + API Gateway ≈ US$ 3 → **≈ US$ 3–5/mês**.

---

## 🚦 Sinais de que é hora de mudar

| Sinal | Para onde ir |
|---|---|
| Fatura de Lambda/API GW crescendo linearmente com tráfego constante | [Container gerenciado](../container-gerenciado/README.md) |
| Precisa de WebSockets/streaming longo | Containers (ECS/EKS) |
| Cold start virou reclamação de usuário | SnapStart/Provisioned Concurrency ou containers |
| A função ficou enorme e com deploy lento | Separar em funções por domínio → [microsserviços serverless](../../microsservicos/serverless/README.md) |

## 🔁 Alternativas

- **Lambda Function URL** — HTTPS direto na função, sem API Gateway (mais barato, menos recursos).
- **[App Runner / Cloud Run](../container-gerenciado/README.md)** — "serverless de containers", sem limites de 15 min e com scale-to-zero (Cloud Run).
- **Funções por rota** — granularidade maior (veja [microsserviços serverless](../../microsservicos/serverless/README.md)).

[⬅️ Como fazer o deploy](README.md) · [🧱 Voltar ao Monolito](../README.md)
