# ☁️ 02 · Conceitos de Nuvem (Domínio 1 — 24%)

## 1. O que é computação em nuvem

Entrega **sob demanda** de recursos de TI (computação, armazenamento, bancos, redes) pela internet, com **pagamento conforme o uso**.

### Modelos de implantação

| Modelo | Descrição | Exemplo |
|--------|-----------|---------|
| **Nuvem (cloud)** | Tudo na nuvem | Startup 100% na AWS |
| **Híbrido** | Nuvem + on-premises conectados | Banco de dados local + front na AWS (VPN/Direct Connect, Outposts) |
| **On-premises (nuvem privada)** | Tudo no próprio data center | Virtualização local |

### Modelos de serviço

```
        Você gerencia            AWS gerencia
IaaS   ┌──────────────┐        ┌──────────────────────────┐
       │ SO, apps,    │        │ Hardware, rede, virtual. │   ex.: EC2, EBS, VPC
       │ dados        │        │                          │
PaaS   ├──────────────┤        ├──────────────────────────┤
       │ Apps, dados  │        │ SO, runtime, hardware    │   ex.: Elastic Beanstalk, RDS
SaaS   ├──────────────┤        ├──────────────────────────┤
       │ Só o uso     │        │ Tudo                     │   ex.: Amazon Chime, WorkMail
       └──────────────┘        └──────────────────────────┘
```

## 2. As 6 vantagens da nuvem AWS (decorar!)

| # | Vantagem | Significado |
|---|----------|-------------|
| 1 | **Trocar despesa fixa (CapEx) por variável (OpEx)** | Paga só o que usa, sem investir antecipado em datacenter |
| 2 | **Beneficiar-se de economias de escala massivas** | Volume agregado → preços menores |
| 3 | **Parar de adivinhar capacidade** | Escala conforme a demanda; sem sub/superdimensionar |
| 4 | **Aumentar velocidade e agilidade** | Recursos em minutos; experimentar barato |
| 5 | **Parar de gastar com manutenção de datacenters** | Foco no negócio, não em racks e energia |
| 6 | **Ir global em minutos** | Implantar em várias Regiões, mais perto dos clientes |

**Mnemônico:** *"Despesa, Escala, Capacidade, Agilidade, Datacenter, Global"*.

### Elasticidade × Escalabilidade × Alta disponibilidade

| Termo | Ideia | Exemplo |
|-------|-------|---------|
| **Escalabilidade** | Suportar crescimento de carga | Aumentar tamanho da instância (vertical) ou nº de instâncias (horizontal) |
| **Elasticidade** | Escalar **automaticamente** para cima e para baixo | Auto Scaling |
| **Alta disponibilidade** | Sobreviver a falhas de componentes | Multi-AZ |
| **Tolerância a falhas** | Continuar operando mesmo com falha, sem interrupção | Redundância total |
| **Agilidade** | Provisionar/experimentar rapidamente | Ambiente em minutos |

## 3. Infraestrutura global

```mermaid
graph TD
    G[Infraestrutura Global AWS] --> R[Regiões<br/>áreas geográficas]
    R --> AZ[Zonas de Disponibilidade<br/>≥ 3 datacenters isolados por Região*]
    G --> E[Edge Locations<br/>CloudFront / Route 53]
    G --> LZ[Local Zones]
    G --> WL[Wavelength Zones<br/>5G]
    G --> OP[Outposts<br/>hardware AWS no seu DC]
```
*A maioria das Regiões tem 3+ AZs (mínimo 2).*

| Conceito | Detalhe |
|----------|---------|
| **Região** | Localização geográfica (ex.: `sa-east-1` São Paulo, `us-east-1` N. Virgínia). Dados **não saem** da Região sem você autorizar |
| **AZ** | Um ou mais datacenters com energia, rede e refrigeração independentes; conectadas por links de baixa latência. Use **Multi-AZ** para alta disponibilidade |
| **Edge Location** | Pontos de presença para cache (CloudFront) e DNS (Route 53); muito mais numerosas que Regiões |
| **Local Zones** | Extensão de uma Região mais perto de grandes cidades (baixa latência) |
| **Wavelength** | Computação dentro de redes 5G de operadoras |
| **Outposts** | Infra AWS **no seu datacenter** (híbrido) |

**Como escolher uma Região:** 1) **Conformidade/soberania de dados**, 2) **Latência** (proximidade do usuário), 3) **Disponibilidade de serviços**, 4) **Preço** (varia por Região).

## 4. AWS Well-Architected Framework — 6 pilares

```mermaid
mindmap
  root((Well-Architected))
    Excelência Operacional
      Automatizar
      Operações como código
      Melhoria contínua
    Segurança
      Menor privilégio
      Rastreabilidade
      Proteger dados
    Confiabilidade
      Recuperar de falhas
      Escalar horizontalmente
      Testar recuperação
    Eficiência de Desempenho
      Serverless
      Tecnologias certas
      Experimentar
    Otimização de Custos
      Pagar pelo uso
      Medir eficiência
    Sustentabilidade
      Reduzir impacto ambiental
      Maximizar utilização
```

| Pilar | Pergunta-chave |
|-------|----------------|
| Excelência operacional | Como executar e monitorar sistemas e melhorar sempre? |
| Segurança | Como proteger dados, sistemas e ativos? |
| Confiabilidade | Como o sistema se recupera de falhas e atende à demanda? |
| Eficiência de desempenho | Como usar recursos de computação de forma eficiente? |
| Otimização de custos | Como evitar gastos desnecessários? |
| Sustentabilidade | Como minimizar o impacto ambiental? |

Ferramenta: **AWS Well-Architected Tool** (console, revisa suas cargas de trabalho).

### Princípios de design de arquitetura de nuvem
- Projetar para **falhar** (assumir que tudo pode falhar)
- Implementar **elasticidade**
- **Desacoplar** componentes (SQS/SNS)
- Pensar em **paralelização**
- Tratar servidores como **descartáveis** (cattle, not pets)
- Usar **automação** (IaC)

## 5. AWS Cloud Adoption Framework (CAF) — 6 perspectivas

| Perspectiva | Foco | Papéis típicos |
|-------------|------|----------------|
| **Negócios** (Business) | Alinhar TI aos resultados de negócio | CEO, CFO |
| **Pessoas** (People) | Cultura, treinamento, mudança | RH, CIO |
| **Governança** (Governance) | Gestão de riscos, portfólio, finanças | CIO, CFO |
| **Plataforma** (Platform) | Arquitetura, infraestrutura, dados | CTO, arquitetos |
| **Segurança** (Security) | Confidencialidade, integridade, disponibilidade | CISO |
| **Operações** (Operations) | Rodar e monitorar cargas de trabalho | Ops, SRE |

Mnemônico: **N-P-G-P-S-O** → *"Nunca Perca Grandes Prazos, Seja Organizado"*.

## 6. Estratégias de migração — os 7 Rs

```mermaid
flowchart LR
    A[Aplicação legada] --> B{Decisão}
    B -->|Desativar| RT[Retire]
    B -->|Manter on-prem| RN[Retain]
    B -->|Lift-and-shift| RH[Rehost]
    B -->|VMware→VMC| RL[Relocate]
    B -->|Trocar por SaaS| RP[Repurchase]
    B -->|Ajustes leves| RPL[Replatform]
    B -->|Reescrever cloud-native| RF[Refactor / Re-architect]
```

| R | Significado | Exemplo |
|---|-------------|---------|
| **Retire** | Desligar o que não é mais necessário | Apps duplicadas |
| **Retain** | Manter onde está (por ora) | Mainframe com dependências |
| **Rehost** | "Lift-and-shift" sem mudanças | VM → EC2 (usa Application Migration Service) |
| **Relocate** | Mover sem alterar (hypervisor) | VMware → VMware Cloud on AWS |
| **Repurchase** | Trocar por produto SaaS | CRM próprio → Salesforce |
| **Replatform** | "Lift-tinker-and-shift" | BD próprio → RDS |
| **Refactor** | Reescrever para cloud-native | Monólito → microsserviços/serverless |

Ferramentas: **AWS Migration Hub**, **Application Discovery Service**, **Application Migration Service (MGN)**, **DMS**, **Snow Family**.

## 7. Economia de custos da nuvem

- **TCO** (Total Cost of Ownership): considere hardware, energia, pessoal, refrigeração, espaço — não só licenças. Ferramenta: **Pricing Calculator** (substitui o TCO Calculator descontinuado).
- **CapEx → OpEx.**
- Custos **eliminados** na nuvem: compra/manutenção de servidores, datacenter, energia, refrigeração, equipe de infraestrutura física.
- **Rightsizing**: ajustar tamanho de instâncias ao uso real (**Compute Optimizer**, Cost Explorer).
- **Licenciamento**: *License Included* × *BYOL* (Bring Your Own License).

## 🔑 Resumo para a prova
- Decore **6 vantagens**, **6 pilares**, **6 perspectivas CAF**, **7 Rs**.
- Região = geografia; AZ = datacenters isolados; Edge = cache/DNS.
- Alta disponibilidade → **Multi-AZ**. Menor latência global → **Edge/CloudFront**.
