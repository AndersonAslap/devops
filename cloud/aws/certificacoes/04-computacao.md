# 💻 04 · Computação (Domínio 3 — 34%)

## Mapa de serviços de computação

```mermaid
graph TD
    C[Computação AWS] --> VM[Máquinas virtuais<br/>EC2 • Lightsail]
    C --> CT[Containers<br/>ECS • EKS • Fargate • ECR • App Runner]
    C --> SL[Serverless<br/>Lambda • Fargate]
    C --> PA[PaaS<br/>Elastic Beanstalk]
    C --> BT[Lote<br/>AWS Batch]
    C --> HY[Híbrido<br/>Outposts]
    C --> SC[Escala e distribuição<br/>Auto Scaling • ELB]
```

## 1. Amazon EC2 (Elastic Compute Cloud)

Servidores virtuais (IaaS). Você escolhe **AMI**, **tipo de instância**, **armazenamento**, **rede**, **Security Group**, **key pair**.

### Famílias de instâncias

| Família | Foco | Exemplos de uso | Letra |
|---------|------|-----------------|-------|
| Uso geral | Equilíbrio CPU/memória/rede | Servidores web, apps | **M, T** |
| Otimizada p/ computação | CPU alta | Processamento em lote, jogos, HPC | **C** |
| Otimizada p/ memória | RAM alta | BD em memória, big data | **R, X** |
| Otimizada p/ armazenamento | IOPS/throughput de disco local | Data warehousing, NoSQL | **I, D** |
| Computação acelerada | GPU/FPGA | ML, gráficos, vídeo | **P, G** |

Mnemônico: **"M-C-R-I-P"** → *Medium (geral), Compute, RAM, I/O, Pictures/GPU*.

### Opções de compra (MUITO cobrado)

| Opção | Desconto | Compromisso | Ideal para |
|-------|----------|-------------|------------|
| **On-Demand** | 0% | Nenhum; por segundo/hora | Cargas imprevisíveis, curto prazo, testes |
| **Reserved Instances (Standard)** | até ~72% | 1 ou 3 anos | Uso estável e previsível; escolhe tipo/região |
| **Reserved (Convertible)** | até ~66% | 1 ou 3 anos | Permite trocar atributos de instância |
| **Savings Plans** | até ~72% | 1 ou 3 anos de **US$/hora** | Flexível (Compute SP vale p/ EC2, Fargate, Lambda) |
| **Spot Instances** | até **90%** | Nenhum; AWS pode **interromper** (aviso de 2 min) | Cargas **tolerantes a falhas**: batch, análise, CI |
| **Dedicated Hosts** | variável | Servidor físico **inteiro dedicado** | **Licenças por soquete/núcleo** (BYOL), conformidade |
| **Dedicated Instances** | variável | Hardware dedicado a você (sem controle do host) | Isolamento de hardware |
| **Capacity Reservations** | — | Reserva capacidade em uma AZ, sem desconto | Garantir capacidade em eventos críticos |

```
Preço ▼ (menor)  Spot  <  Reserved/Savings  <  On-Demand  ▲ (maior)
Flexibilidade:   Alta (OD) ........................ Baixa (RI)
```

### Ciclo de vida de instância
`pending → running → stopping → stopped → terminated`
- **Stop**: não cobra computação (EBS continua cobrando). **Terminate**: exclui.
- **Hibernate**: salva RAM no EBS.

### Extras
- **AMI**: imagem (SO + software); regional.
- **User data**: script na inicialização.
- **Key pair**: acesso SSH. **EC2 Instance Connect / Session Manager** para acesso sem chave aberta.
- **Placement groups**: Cluster (baixa latência), Spread (isolar falhas), Partition.
- **Elastic IP**: IPv4 público fixo.

## 2. Auto Scaling + Elastic Load Balancing

```mermaid
graph LR
    U[Usuários] --> ELB[Elastic Load Balancer]
    ELB --> A1[EC2 AZ-a]
    ELB --> A2[EC2 AZ-b]
    ELB --> A3[EC2 AZ-c]
    ASG[Auto Scaling Group<br/>min / desejado / máx] -. adiciona/remove .-> A1
    CW[CloudWatch alarmes] -. dispara .-> ASG
```

### EC2 Auto Scaling
- Adiciona/remove instâncias automaticamente (**elasticidade**).
- **Min / Desejado / Máx**; política: escala dinâmica, agendada, preditiva.
- Substitui instâncias não saudáveis (**health checks**).
- Os recursos (instâncias) em geral custam; o Auto Scaling em si é grátis.

### Elastic Load Balancing

| Tipo | Camada | Uso |
|------|--------|-----|
| **ALB** (Application) | 7 (HTTP/HTTPS) | Roteamento por URL/host, microsserviços, containers |
| **NLB** (Network) | 4 (TCP/UDP) | Ultra desempenho, IP estático, milhões req/s |
| **GWLB** (Gateway) | 3 | Appliances de terceiros (firewalls, IDS) |
| **CLB** (Classic) | 4/7 | Legado |

Distribui entre **instâncias saudáveis** em várias AZs.

## 3. AWS Lambda — Serverless

- Executa **código em resposta a eventos**, **sem gerenciar servidores**.
- **Paga por invocações + duração** (ms) e memória; **sem custo ocioso**.
- **Limite**: até **15 minutos** por execução.
- Escala automaticamente.
- Gatilhos: S3, API Gateway, DynamoDB Streams, SQS, EventBridge, SNS…

```mermaid
graph LR
    S3[📦 Upload no S3] -->|evento| L[λ Lambda<br/>gera thumbnail]
    L --> S3b[📦 Bucket destino]
    L --> DDB[(DynamoDB)]
```

## 4. Containers

| Serviço | O que é |
|---------|---------|
| **Amazon ECS** | Orquestrador de containers **proprietário** AWS (Docker) |
| **Amazon EKS** | **Kubernetes** gerenciado |
| **AWS Fargate** | Motor **serverless** para ECS/EKS — sem gerenciar servidores/instâncias |
| **Amazon ECR** | **Registro** de imagens de containers |
| **AWS App Runner** | Implanta apps web/APIs containerizadas com mínimo esforço |

```
ECS/EKS com EC2  → você gerencia as instâncias (cluster)
ECS/EKS com Fargate → AWS gerencia a infra (serverless)
```

## 5. Outros serviços de computação

| Serviço | Para quê |
|---------|----------|
| **Elastic Beanstalk** | **PaaS**: envie o código (Java, .NET, Node, Python…), a AWS provisiona EC2, ELB, Auto Scaling; você mantém controle |
| **Amazon Lightsail** | VPS simples e **preço previsível** (sites, blogs, apps pequenos) — "EC2 simplificado" |
| **AWS Batch** | Executa **jobs em lote** em escala (usa EC2/Spot/Fargate) |
| **AWS Outposts** | Racks/servidores AWS **no seu datacenter** (híbrido) |
| **AWS Wavelength** | Computação em borda 5G |
| **EC2 Image Builder** | Automatiza criação de AMIs |
| **AWS Compute Optimizer** | Recomenda **rightsizing** com ML |

## Quando usar o quê?

| Cenário | Resposta |
|---------|----------|
| Controle total do SO | EC2 |
| Código curto acionado por evento, sem servidor | Lambda |
| Containers sem gerenciar servidores | Fargate |
| Kubernetes | EKS |
| Subir app rápido sem se preocupar com infra | Elastic Beanstalk |
| Site simples/barato previsível | Lightsail |
| Job de processamento pesado e tolerante a falhas | Batch + Spot |
| Dividir tráfego entre instâncias | ELB |
| Ajustar nº de instâncias à demanda | Auto Scaling |

## 🔑 Resumo para a prova
- **Spot = mais barato, pode ser interrompido. Reserved/SP = compromisso. On-Demand = flexível. Dedicated Host = licença/compliance.**
- **Lambda**: serverless, evento, ≤ 15 min, paga por uso.
- **Fargate** = containers serverless. **EKS** = Kubernetes. **ECS** = orquestrador AWS.
- **ELB** distribui; **Auto Scaling** ajusta capacidade; juntos = alta disponibilidade + elasticidade.
