# 🌐 07 · Redes e Entrega de Conteúdo (Domínio 3)

## 1. Amazon VPC (Virtual Private Cloud)

Rede **virtual isolada** logicamente na AWS. Abrange **uma Região** (várias AZs); **sub-redes** vivem em **uma AZ**.

```
┌───────────────────────── Região ─────────────────────────────┐
│ ┌────────────────────── VPC 10.0.0.0/16 ──────────────────┐ │
│ │  ┌──── AZ-a ────────┐        ┌──── AZ-b ────────┐       │ │
│ │  │ Sub-rede PÚBLICA │        │ Sub-rede PÚBLICA │       │ │
│ │  │ 10.0.1.0/24      │        │ 10.0.2.0/24      │       │ │
│ │  │  [ EC2 web ]     │        │  [ EC2 web ]     │       │ │
│ │  │  [NAT Gateway]   │        │                  │       │ │
│ │  ├──────────────────┤        ├──────────────────┤       │ │
│ │  │ Sub-rede PRIVADA │        │ Sub-rede PRIVADA │       │ │
│ │  │ 10.0.3.0/24      │        │ 10.0.4.0/24      │       │ │
│ │  │  [ RDS ]         │        │  [ RDS standby ] │       │ │
│ │  └──────────────────┘        └──────────────────┘       │ │
│ └──────────────┬──────────────────────────────────────────┘ │
│        Internet Gateway (IGW)                                │
└───────────────┼──────────────────────────────────────────────┘
             Internet
```

```mermaid
graph TB
    INT((Internet)) --> IGW[Internet Gateway]
    IGW --> RT1[Route table pública]
    RT1 --> PUB[Sub-rede pública<br/>EC2 web, NAT GW]
    PUB --> NAT[NAT Gateway]
    NAT --> RT2[Route table privada]
    RT2 --> PRIV[Sub-rede privada<br/>RDS, apps internas]
```

| Componente | Função |
|------------|--------|
| **Sub-rede pública** | Tem rota para o **Internet Gateway** |
| **Sub-rede privada** | **Sem** rota direta para a internet |
| **Internet Gateway (IGW)** | Porta entre a VPC e a internet (entrada/saída) |
| **NAT Gateway** | Permite que **recursos privados saiam** para a internet (ex.: atualizações), sem receber conexões de entrada; fica em sub-rede **pública** |
| **Route Table** | Regras de roteamento da sub-rede |
| **Security Group** | Firewall **stateful** por instância |
| **Network ACL** | Firewall **stateless** por sub-rede |
| **VPC Flow Logs** | Captura metadados do tráfego IP (IPs, portas) |
| **VPC Peering** | Conexão **privada** entre 2 VPCs (não transitiva) |
| **Transit Gateway** | **Hub** central conectando muitas VPCs e redes on-premises (topologia hub-and-spoke) |
| **VPC Endpoints** | Acesso privado a serviços AWS **sem internet**: **Gateway endpoint** (S3 e DynamoDB, gratuito) e **Interface endpoint** (PrivateLink, a maioria dos serviços) |
| **AWS PrivateLink** | Expõe serviços privadamente entre VPCs/contas |
| **Egress-only IGW** | Saída IPv6 apenas |

> **VPC padrão (default VPC)**: criada em cada Região, com sub-redes públicas, pronta para uso.

## 2. Conectividade híbrida

| Opção | Característica | Uso |
|-------|----------------|-----|
| **AWS Site-to-Site VPN** | Túnel **IPsec criptografado** pela **internet pública**; rápido de configurar; menor custo | Conexão rápida/backup |
| **AWS Client VPN** | Usuários individuais conectam à VPC/on-prem (OpenVPN) | Acesso remoto de funcionários |
| **AWS Direct Connect** | **Link físico dedicado e privado** (1/10/100 Gbps); **não passa pela internet**; baixa latência e **custo de transferência menor**; leva semanas para provisionar | Cargas pesadas, desempenho consistente |
| **Direct Connect + VPN** | Criptografia sobre link dedicado | Segurança + desempenho |

```mermaid
graph LR
    ONP[🏢 Data center on-premises] -- VPN IPsec / Internet --> VPC[(VPC)]
    ONP == Direct Connect / link privado ==> VPC
```

**Regra de bolso:** *"rápido e barato" → VPN; "dedicado, consistente, alto volume" → Direct Connect.*

## 3. Amazon Route 53 — DNS

- DNS **altamente disponível, escalável**, **100% SLA**; registro de domínios; health checks.
- **Políticas de roteamento**:

| Política | Comportamento |
|----------|---------------|
| **Simple** | Um recurso |
| **Weighted** | Divide tráfego por pesos (testes A/B, canary) |
| **Latency** | Envia para a Região de **menor latência** |
| **Failover** | Ativo/passivo com health check (**DR**) |
| **Geolocation** | Baseado na **localização do usuário** (conformidade, idioma) |
| **Geoproximity** | Por proximidade geográfica (com bias) |
| **Multi-value** | Vários IPs saudáveis |

## 4. Amazon CloudFront — CDN

- **Content Delivery Network**: cacheia conteúdo em **Edge Locations** → **menor latência** global.
- Origens: S3, ALB, EC2, servidores HTTP.
- Protege com **Shield + WAF**, HTTPS, **OAC** (Origin Access Control) para S3 privado.
- Conteúdo **estático e dinâmico** (streaming).

## 5. AWS Global Accelerator

- Usa a **rede global da AWS** e **2 IPs anycast estáticos** para encaminhar tráfego ao endpoint ideal (ALB, NLB, EC2).
- Melhora **desempenho e disponibilidade** de TCP/UDP (não cacheia).

| | **CloudFront** | **Global Accelerator** |
|---|---|---|
| Cache | **Sim** (conteúdo) | **Não** |
| Protocolos | HTTP/HTTPS | TCP/UDP |
| Ideal | Sites, vídeos, APIs cacheáveis | Jogos, VoIP, IoT, IPs estáticos, failover |

## 6. Outros

| Serviço | Função |
|---------|--------|
| **Amazon API Gateway** | Cria, publica e protege **APIs REST/HTTP/WebSocket** (frente de Lambda) |
| **Elastic Load Balancing** | Distribui tráfego (ver cap. 04) |
| **AWS Cloud Map / App Mesh** | Descoberta / malha de serviços |
| **AWS Network Manager / Reachability Analyzer** | Visualizar e diagnosticar conectividade |

## Quando usar o quê?

| Cenário | Resposta |
|---------|----------|
| Isolar recursos em rede privada | VPC |
| Instância privada precisa baixar updates | NAT Gateway |
| Acessar S3 sem passar pela internet | VPC Gateway Endpoint |
| Conectar centenas de VPCs/on-prem | Transit Gateway |
| Ligar escritório à AWS rapidamente | Site-to-Site VPN |
| Link privado dedicado, desempenho constante | Direct Connect |
| Entregar conteúdo estático global com baixa latência | CloudFront |
| IP fixo global + failover entre Regiões | Global Accelerator |
| DNS + roteamento por latência | Route 53 |
| Expor API serverless | API Gateway + Lambda |

## 🔑 Resumo para a prova
- **Pública = IGW. Privada que precisa sair = NAT GW.**
- **SG stateful/instância; NACL stateless/sub-rede.**
- **VPN = internet criptografada; Direct Connect = privado dedicado.**
- **CloudFront = cache na borda; Global Accelerator = IPs anycast/rede AWS.**
- **Route 53** = DNS + políticas (latency, failover, geolocation, weighted).
