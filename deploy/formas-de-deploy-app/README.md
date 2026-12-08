# 🚀 Formas de Deploy de Aplicações

> Material de estudo e consulta sobre **como implantar (fazer deploy) aplicações backend e frontend** — explicando **como cada forma funciona**, **como fazer na prática** e, principalmente, **quando usar, quando não usar e quais são os trade-offs** de cada escolha. Não há código de aplicação aqui: o foco é **arquitetura de deploy**, com diagramas de solução, fluxos e exemplos de configuração prontos para adaptar.

<p align="center">
  <img src="backend/estilos-arquiteturais.svg" alt="Estilos de arquitetura de backend" width="900">
</p>

---

## 🗺️ O que você vai encontrar

| Área | Estilos | Formas de deploy | Cenários |
|---|---|---|:-:|
| ⚙️ [**Backend**](backend/README.md) | 🧱 Monolito · 🔀 Distribuído · 🧩 Microsserviços | 🖥️ EC2 · 🗄️ VM · ☸️ EKS · 📦 Container gerenciado · λ Serverless · 🟩 NGINX | **18** |
| 🎨 [**Frontend**](frontend/README.md) | 🧱 Monolito (SPA/SSG/SSR) | 🖥️ EC2 · 🗄️ VM · 🟩 NGINX · 🌍 CloudFront · 🪣 S3 · 🐳 Containers · 📦 Container gerenciado | **7** |

Cada cenário é uma pasta com **três arquivos**:

| Arquivo | Conteúdo |
|---|---|
| `arquitetura.svg` | 🖼️ Desenho da solução com ícones de cloud, grupos (Região, VPC, subnets, cluster) e o **fluxo numerado** |
| `README.md` | 🛠️ **Como funciona** (conceitos, componentes, diagramas de sequência) e **como fazer** (passo a passo com comandos, Terraform/CloudFormation/SAM, manifests Kubernetes, configs de NGINX, pipelines CI/CD), estratégias de atualização, observabilidade, checklist e problemas comuns |
| `QUANDO-USAR.md` | ⚖️ **Quando usar**, **quando NÃO usar**, tabela de **trade-offs**, notas por critério, posição no quadrante, custos de referência, sinais de que é hora de migrar e alternativas |

---

## 🧭 Por onde começar

```mermaid
flowchart LR
    A([Quero escolher<br/>como fazer deploy]) --> B{Backend ou<br/>Frontend?}
    B -->|Backend| C[🧭 Guia de decisão<br/>do backend]
    B -->|Frontend| D[🧭 Guia de decisão<br/>do frontend]
    C --> E[Estilo: monolito,<br/>distribuído ou microsserviços]
    E --> F[Plataforma: EC2, VM, EKS,<br/>container gerenciado, serverless, NGINX]
    D --> G[Estático ou SSR?]
    G --> H[S3, CloudFront, NGINX, VM,<br/>EC2, containers, container gerenciado]
    F & H --> I[📄 README.md: como fazer]
    F & H --> J[⚖️ QUANDO-USAR.md: trade-offs]
```

- 🧭 [Guia de decisão — Backend](backend/GUIA-DE-DECISAO.md)
- 🧭 [Guia de decisão — Frontend](frontend/GUIA-DE-DECISAO.md)

---

## 📚 Índice completo

### ⚙️ Backend

| | 🖥️ EC2 | 🗄️ VM | ☸️ EKS | 📦 Container gerenciado | λ Serverless | 🟩 NGINX |
|---|---|---|---|---|---|---|
| 🧱 [**Monolito**](backend/monolito/README.md) | [como](backend/monolito/ec2/README.md) · [quando](backend/monolito/ec2/QUANDO-USAR.md) | [como](backend/monolito/vm/README.md) · [quando](backend/monolito/vm/QUANDO-USAR.md) | [como](backend/monolito/eks/README.md) · [quando](backend/monolito/eks/QUANDO-USAR.md) | [como](backend/monolito/container-gerenciado/README.md) · [quando](backend/monolito/container-gerenciado/QUANDO-USAR.md) | [como](backend/monolito/serverless/README.md) · [quando](backend/monolito/serverless/QUANDO-USAR.md) | [como](backend/monolito/nginx/README.md) · [quando](backend/monolito/nginx/QUANDO-USAR.md) |
| 🔀 [**Distribuído**](backend/distribuido/README.md) | [como](backend/distribuido/ec2/README.md) · [quando](backend/distribuido/ec2/QUANDO-USAR.md) | [como](backend/distribuido/vm/README.md) · [quando](backend/distribuido/vm/QUANDO-USAR.md) | [como](backend/distribuido/eks/README.md) · [quando](backend/distribuido/eks/QUANDO-USAR.md) | [como](backend/distribuido/container-gerenciado/README.md) · [quando](backend/distribuido/container-gerenciado/QUANDO-USAR.md) | [como](backend/distribuido/serverless/README.md) · [quando](backend/distribuido/serverless/QUANDO-USAR.md) | [como](backend/distribuido/nginx/README.md) · [quando](backend/distribuido/nginx/QUANDO-USAR.md) |
| 🧩 [**Microsserviços**](backend/microsservicos/README.md) | [como](backend/microsservicos/ec2/README.md) · [quando](backend/microsservicos/ec2/QUANDO-USAR.md) | [como](backend/microsservicos/vm/README.md) · [quando](backend/microsservicos/vm/QUANDO-USAR.md) | [como](backend/microsservicos/eks/README.md) · [quando](backend/microsservicos/eks/QUANDO-USAR.md) | [como](backend/microsservicos/container-gerenciado/README.md) · [quando](backend/microsservicos/container-gerenciado/QUANDO-USAR.md) | [como](backend/microsservicos/serverless/README.md) · [quando](backend/microsservicos/serverless/QUANDO-USAR.md) | [como](backend/microsservicos/nginx/README.md) · [quando](backend/microsservicos/nginx/QUANDO-USAR.md) |

### 🎨 Frontend (monolito)

| Forma | Ideia | Docs |
|---|---|---|
| 🪣 S3 | Bucket como site estático | [como](frontend/monolito/s3/README.md) · [quando](frontend/monolito/s3/QUANDO-USAR.md) |
| 🌍 CloudFront | CDN global + S3 privado (padrão recomendado) | [como](frontend/monolito/cloudfront/README.md) · [quando](frontend/monolito/cloudfront/QUANDO-USAR.md) |
| 🟩 NGINX | Servidor web: SPA fallback, cache, proxy `/api`, SSR | [como](frontend/monolito/nginx/README.md) · [quando](frontend/monolito/nginx/QUANDO-USAR.md) |
| 🗄️ VM | VM Linux + NGINX, releases com symlink | [como](frontend/monolito/vm/README.md) · [quando](frontend/monolito/vm/QUANDO-USAR.md) |
| 🖥️ EC2 | ASG + ALB, SPA ou SSR | [como](frontend/monolito/ec2/README.md) · [quando](frontend/monolito/ec2/QUANDO-USAR.md) |
| 🐳 Containers | Docker multi-stage + Compose/Traefik | [como](frontend/monolito/containers/README.md) · [quando](frontend/monolito/containers/QUANDO-USAR.md) |
| 📦 Container gerenciado | ECS Fargate / App Runner para SSR | [como](frontend/monolito/container-gerenciado/README.md) · [quando](frontend/monolito/container-gerenciado/QUANDO-USAR.md) |

---

## 🎯 Respostas rápidas (o "TL;DR" do material)

| Situação | Recomendação inicial |
|---|---|
| Backend novo, um time, na AWS | 🧱 Monolito modular em 📦 **ECS Fargate** |
| API com uso baixo/irregular | 🧱 Monolito em λ **Lambda** ("Lambdalith") |
| Jobs lentos, relatórios, integrações | 🔀 **Distribuído**: API + SQS + workers (Fargate ou Lambda) |
| Muitos times e serviços, plataforma madura | 🧩 **Microsserviços** em ☸️ **EKS** (ou ECS até ~30 serviços) |
| Sem nuvem pública (regulação/on-prem) | 🗄️ **VMs + NGINX** (ou Kubernetes on-prem) |
| SPA/SSG em produção | 🌍 **CloudFront + S3** |
| Frontend com SSR (Next.js/Nuxt) | 📦 **ECS Fargate/App Runner + CloudFront** |
| Intranet/on-prem | 🟩 **NGINX** em 🗄️ **VM** ou 🐳 container |

---

## 🧱 Convenções do material

- **Idioma:** português do Brasil; nomes de serviços e comandos no original.
- **Nuvem de referência:** AWS (com equivalentes de outras nuvens quando relevante). VM e NGINX são agnósticos.
- **Custos:** sempre **ordem de grandeza** (us-east-1, preço sob demanda) para comparar opções — confirme na [AWS Pricing Calculator](https://calculator.aws/).
- **Notas e quadrantes** são comparativos e opinativos, para orientar a discussão — não são benchmarks.
- **Diagramas:** `arquitetura.svg` (desenho da solução) + diagramas **Mermaid** dentro dos documentos (renderizados pelo GitHub/GitLab e pela maioria dos editores Markdown).

Legenda de cores dos ícones (padrão AWS):

| Cor | Categoria |
|---|---|
| 🟧 Laranja | Computação e containers (EC2, Lambda, ECS, EKS, Fargate) |
| 🟪 Roxo | Rede e entrega de conteúdo (ALB, CloudFront, Route 53, VPC) |
| 🟩 Verde | Armazenamento (S3) |
| 🟣 Magenta | Bancos de dados (RDS, Aurora, DynamoDB, ElastiCache) |
| 🩷 Rosa | Integração e gerenciamento (SQS, SNS, EventBridge, API Gateway, CloudWatch) |
| 🟥 Vermelho | Segurança (WAF, ACM, Secrets Manager, IAM) |
| 🔷 Azul | Kubernetes / Docker / PostgreSQL |

---

## 🛠️ Regerando os diagramas

Os SVGs são gerados por código (sem dependências externas):

```bash
python3 _ferramentas/diagramas.py                 # gera todos os arquitetura.svg
python3 _ferramentas/diagramas.py --png /tmp/png  # também gera PNGs (requer: pip install cairosvg)
```

- `_ferramentas/svgkit.py` — biblioteca de ícones, grupos e setas.
- `_ferramentas/diagramas.py` — especificação de cada diagrama (nós, grupos, conexões e passos do fluxo).

---

## 📁 Estrutura

```
.
├── README.md                  ← você está aqui
├── CLAUDE.md                  ← instruções para o Claude Code manter o material
├── PROGRESSO.md               ← diário de construção do material
├── _ferramentas/              ← gerador de diagramas SVG
├── backend/
│   ├── README.md · GUIA-DE-DECISAO.md · estilos-arquiteturais.svg
│   ├── monolito/        {ec2, vm, eks, container-gerenciado, serverless, nginx}/
│   ├── distribuido/     {ec2, vm, eks, container-gerenciado, serverless, nginx}/
│   └── microsservicos/  {ec2, vm, eks, container-gerenciado, serverless, nginx}/
└── frontend/
    ├── README.md · GUIA-DE-DECISAO.md
    └── monolito/        {ec2, vm, nginx, cloudfront, s3, containers, container-gerenciado}/
                         (cada pasta: README.md · QUANDO-USAR.md · arquitetura.svg)
```
