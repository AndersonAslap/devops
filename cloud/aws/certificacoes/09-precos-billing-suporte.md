# 💰 09 · Preços, Faturamento e Suporte (Domínio 4 — 12%)

## 1. Princípios de preço da AWS

```mermaid
graph LR
    A[Pague conforme o uso<br/>pay-as-you-go] --> B[Pague menos<br/>ao reservar]
    B --> C[Pague menos<br/>com volume]
    C --> D[Cresça sem<br/>contratos longos]
```

| Princípio | Exemplo |
|-----------|---------|
| **Pay-as-you-go** | EC2 por segundo, Lambda por ms |
| **Pagar menos ao reservar** | Reserved Instances / Savings Plans (até 72%) |
| **Pagar menos com mais volume** | S3: preço por GB cai com o volume (*tiered pricing*) |
| **Pagar menos com o crescimento da AWS** | Reduções de preço contínuas |

### Os 3 fundamentos de custo
Você paga por: **Computação**, **Armazenamento** e **Transferência de dados de saída**.
- **Transferência de ENTRADA (internet → AWS): gratuita.**
- **Saída (AWS → internet): cobrada.**
- **Entre serviços na mesma Região / mesma AZ via IP privado**: geralmente grátis ou menor.
- **Entre Regiões ou AZs**: cobrança.

### O que é gratuito (geralmente)
- IAM, Organizations (consolidado), VPC, Auto Scaling, CloudFormation (só paga os recursos), Elastic Beanstalk (só os recursos), Consolidated Billing, tráfego de entrada, Shield Standard, Trusted Advisor básico.

## 2. AWS Free Tier

| Tipo | Descrição | Exemplo |
|------|-----------|---------|
| **Always Free** | Não expira | Lambda 1M requisições/mês, DynamoDB 25 GB |
| **12 meses grátis** | Após criar a conta | EC2 t2/t3.micro 750 h/mês, S3 5 GB (modelo clássico) |
| **Trials de curto prazo** | Teste por um período | SageMaker, Redshift, Inspector |

> ⚠️ A AWS passou a oferecer **créditos para novas contas** em um novo modelo de free tier (conta "free plan" com créditos e limite de tempo). Confira as regras vigentes no site; para a prova, conheça os **três tipos** clássicos acima.

## 3. Ferramentas de gestão de custos

| Ferramenta | Para quê | Mnemônico |
|------------|----------|-----------|
| **AWS Pricing Calculator** | **Estimar** custos de uma arquitetura **antes** de usar | "Calcular **antes**" |
| **AWS Cost Explorer** | **Visualizar e analisar** custos/uso **históricos** e **prever** (até 12 meses); filtros por serviço/tag | "Analisar **depois**" |
| **AWS Budgets** | Definir **orçamentos** e **alertas** (custo, uso, RI/SP coverage); ações automáticas | "**Alertar**" |
| **AWS Cost and Usage Report (CUR)** | Relatório **mais detalhado** possível (CSV/Parquet no S3) | "Detalhe máximo" |
| **AWS Cost Anomaly Detection** | Detecta **gastos anômalos** com ML | "Anomalias" |
| **Billing Dashboard / Bills** | Fatura mensal, pagamentos | — |
| **Cost allocation tags** | **Etiquetas** (ex.: `Projeto=X`) para **rastrear custos** por projeto/departamento | "Rastrear" |
| **AWS Billing Conductor** | Faturamento personalizado/showback | — |
| **Compute Optimizer** | Rightsizing | — |
| **Trusted Advisor** | Checks de custo (recursos ociosos) | — |

### Tags: tipos
- **AWS-generated tags** (ex.: `aws:createdBy`)
- **User-defined tags** (você cria)
Ambas precisam ser **ativadas** como *cost allocation tags* no Billing para aparecerem em relatórios.

## 4. AWS Organizations e Faturamento Consolidado

```mermaid
graph TD
    ROOT[Conta de gerenciamento<br/>paga a fatura única] --> OU1[OU Produção]
    ROOT --> OU2[OU Desenvolvimento]
    OU1 --> A1[Conta A]
    OU1 --> A2[Conta B]
    OU2 --> A3[Conta C]
```

| Benefício | Detalhe |
|-----------|---------|
| **Faturamento consolidado** | Uma fatura para todas as contas |
| **Descontos por volume agregados** | Uso somado reduz o preço por tier |
| **Compartilhamento de RIs/Savings Plans** | Entre contas da organização |
| **SCPs** | Governança de permissões |
| **Automação de criação de contas** | Via API |

## 5. Planos de suporte AWS

| | **Basic** | **Developer** | **Business** | **Enterprise On-Ramp** | **Enterprise** |
|---|---|---|---|---|---|
| **Custo** | Grátis | ~US$ 29/mês | A partir de ~US$ 100/mês | ~US$ 5.500/mês | A partir de ~US$ 15.000/mês |
| **Público** | Todos | Teste/dev | **Produção** | Cargas críticas | Cargas **críticas** em escala |
| **Suporte técnico** | ❌ (só fóruns/atendimento a conta e cobrança) | E-mail, horário comercial (1 contato) | **24/7** telefone, chat, e-mail (ilimitado) | 24/7 | 24/7 |
| **Trusted Advisor** | Checks **básicos** (segurança e limites) | Checks básicos | **Todos os checks** | Todos | Todos |
| **Health Dashboard** | Geral | Geral | **Personalizado** (Personal) | Personalizado | Personalizado |
| **TAM** | ❌ | ❌ | ❌ | **Pool** de TAMs | **TAM designado** |
| **Concierge** | ❌ | ❌ | ❌ | ❌ | ✅ |
| **Tempo de resposta (sistema de produção com problema)** | — | < 12 h | **< 4 h** | < 4 h | < 4 h |
| **Sistema de produção parado** | — | — | **< 1 h** | **< 1 h** | **< 1 h** |
| **Crítico para o negócio parado** | — | — | — | **< 30 min** | **< 15 min** |
| **Revisão Well-Architected** | ❌ | ❌ | Limitada | Sim | Sim (completa) |
| **Infrastructure Event Management** | ❌ | ❌ | Pago à parte | Sim (limitado) | Incluído |

**Decorar:**
- **Basic** = grátis, sem suporte técnico.
- **Developer** = só e-mail, **horário comercial**, 1 contato.
- **Business** = **24/7**, **todos os checks do Trusted Advisor**, IaC/API.
- **Enterprise On-Ramp** = **pool de TAMs**, resposta 30 min.
- **Enterprise** = **TAM dedicado**, **Concierge**, resposta 15 min.

> ⚠️ **Atualização:** a AWS anunciou novos planos de suporte (*Business Support+*, *Enterprise Support* renovado e *Unified Operations*) que convivem/substituem gradualmente os planos legados. A prova CLF-C02 ainda segue o conjunto clássico acima; **confira o Exam Guide** para ver se o escopo mudou.

### Outros recursos de suporte
- **AWS Trusted Advisor**: 6 categorias — **Custo, Desempenho, Segurança, Tolerância a Falhas, Limites de Serviço, Excelência Operacional**.
- **AWS Support Center** abre casos.
- **AWS re:Post**: comunidade de perguntas e respostas.
- **AWS Professional Services**: consultoria global da AWS (projetos).
- **AWS Partner Network (APN)**: parceiros (consultoria, ISVs).
- **AWS Marketplace**: software de terceiros.
- **AWS Managed Services (AMS)**: AWS opera sua infraestrutura.
- **AWS Knowledge Center**, **documentação**, **whitepapers**, **Prescriptive Guidance**.
- **AWS IQ**: contratar especialistas certificados.
- **AWS Activate**: programa para startups.

## 6. Modelos de preço: resumo EC2/outros

| Necessidade | Escolha |
|-------------|---------|
| Imprevisível / curto prazo | On-Demand |
| Estável por 1–3 anos | Reserved / Savings Plans |
| Interruptível e barato | Spot |
| Licença por servidor físico | Dedicated Host |

Outros: **S3 Intelligent-Tiering / Lifecycle** (otimizar armazenamento), **Auto Scaling** (pagar só o necessário), **Rightsizing**, **desligar recursos ociosos**, **Cost Anomaly Detection**.

## 🔑 Resumo para a prova
- **Pricing Calculator** (estimar antes) · **Cost Explorer** (analisar histórico) · **Budgets** (alertas) · **CUR** (detalhe) · **Tags** (rastreio).
- **Organizations** = fatura consolidada + desconto por volume.
- **Entrada grátis; saída paga.**
- **Business** = 24/7 + todos os checks TA. **Enterprise** = TAM + Concierge.
