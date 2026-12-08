# 🛢️ 06 · Banco de Dados (Domínio 3)

```mermaid
graph TD
    DB[Bancos AWS] --> REL[Relacionais SQL<br/>RDS • Aurora]
    DB --> NOSQL[NoSQL<br/>DynamoDB • DocumentDB • Keyspaces]
    DB --> MEM[Em memória<br/>ElastiCache • MemoryDB]
    DB --> GR[Grafo<br/>Neptune]
    DB --> DW[Data Warehouse<br/>Redshift]
    DB --> TS[Séries temporais<br/>Timestream]
    DB --> MIG[Migração<br/>DMS • SCT]
```

## Árvore de decisão

```mermaid
flowchart TD
    A{Tipo de dado/uso} -->|Relacional, SQL, joins| B{Precisa de alto desempenho/nuvem-nativo?}
    B -->|Sim| AUR[Aurora]
    B -->|Não| RDS[RDS]
    A -->|Chave-valor, ms, escala massiva, serverless| DDB[DynamoDB]
    A -->|Cache, latência de microssegundos| EC[ElastiCache]
    A -->|Analytics/BI sobre petabytes, colunar| RS[Redshift]
    A -->|Documentos JSON compatível MongoDB| DOC[DocumentDB]
    A -->|Relacionamentos/redes sociais/fraude| NEP[Neptune]
    A -->|IoT / métricas ao longo do tempo| TS[Timestream]
    A -->|Cassandra| KS[Keyspaces]
```

## 1. Amazon RDS (Relational Database Service)

- BD **relacional gerenciado** em instâncias que você dimensiona.
- **Engines**: MySQL, PostgreSQL, MariaDB, Oracle, SQL Server, (e **Aurora**).
- **AWS gerencia**: hardware, SO, instalação, patches, backups automáticos, failover.
- **Você gerencia**: esquema, consultas, usuários do BD, segurança de rede (SG), otimização.
- **Não** tem acesso SSH ao SO (exceto RDS Custom).

| Recurso | Descrição |
|---------|-----------|
| **Multi-AZ** | Réplica **síncrona** em outra AZ para **alta disponibilidade/failover** automático (não para escalar leitura) |
| **Read Replicas** | Réplicas **assíncronas** para **escalar leitura** (podem ser em outra Região) |
| **Backups automáticos** | Retenção até 35 dias + *point-in-time recovery*; snapshots manuais |
| **Criptografia** | KMS em repouso, TLS em trânsito |
| **RDS Proxy** | Pool de conexões (menos conexões abertas) |

> ⚠️ **Multi-AZ = disponibilidade; Read Replica = desempenho de leitura.**

## 2. Amazon Aurora

- Compatível com **MySQL e PostgreSQL**, **nativo da nuvem**.
- Até **5× mais rápido que MySQL** e **3× que PostgreSQL** padrão (marketing AWS).
- Armazenamento **replica 6 cópias em 3 AZs**, cresce automaticamente até 128 TiB.
- Até **15 réplicas de leitura**, failover rápido.
- **Aurora Serverless**: escala capacidade automaticamente (cargas intermitentes).
- **Aurora Global Database**: replicação entre Regiões (latência baixa, DR).
- Custo ≈ 1/10 do BD comercial.

## 3. Amazon DynamoDB

- **NoSQL chave-valor e documentos**, **totalmente gerenciado e serverless**.
- Latência de **milissegundos de um dígito**, escala quase ilimitada.
- Replica automaticamente em **3 AZs**.
- Modos de capacidade: **On-Demand** ou **Provisionado** (com Auto Scaling).
- **Global Tables**: multi-Região, multi-ativa.
- **DAX**: cache **em memória** para DynamoDB (microssegundos).
- **Streams**, **TTL**, **backup/PITR**, criptografia.
- Casos: jogos, IoT, carrinhos de compras, sessões, alto volume.

## 4. Outros bancos

| Serviço | Tipo | Uso típico |
|---------|------|------------|
| **Amazon ElastiCache** | Em memória (**Redis / Memcached** / Valkey) | Cache, sessões, leaderboard; **reduz carga** do BD |
| **Amazon MemoryDB** | Redis durável em memória | BD primário ultrarrápido |
| **Amazon Redshift** | **Data warehouse colunar** (OLAP) | Analytics/BI em petabytes, SQL; **Redshift Spectrum** consulta S3 |
| **Amazon DocumentDB** | Documentos (**compatível MongoDB**) | Catálogos, perfis |
| **Amazon Neptune** | **Grafo** | Redes sociais, recomendação, detecção de fraude |
| **Amazon Timestream** | Séries temporais | IoT, DevOps, métricas |
| **Amazon Keyspaces** | **Cassandra** gerenciado | Apps Cassandra |
| **Amazon QLDB** | Ledger imutável (*serviço sendo descontinuado — verifique escopo*) | Registro verificável |

## 5. Migração

| Serviço | Função |
|---------|--------|
| **AWS DMS** (Database Migration Service) | Migra BDs para a AWS com **mínimo downtime**; suporta **homogêneas** (Oracle→Oracle) e **heterogêneas** (Oracle→Aurora); replicação contínua |
| **AWS SCT** (Schema Conversion Tool) | Converte **esquema/código** em migrações heterogêneas (usado com DMS) |

## RDS × Aurora × DynamoDB

| | RDS | Aurora | DynamoDB |
|---|-----|--------|----------|
| Modelo | Relacional | Relacional | NoSQL |
| Escala | Vertical + réplicas | Alta, automática | Praticamente ilimitada |
| Gerência | Gerenciado (instância) | Gerenciado (cluster) | **Serverless** |
| Esquema | Fixo | Fixo | Flexível |
| Linguagem | SQL | SQL | API / PartiQL |

## 6. Bancos em EC2 × gerenciado
Instalar BD em EC2 = **você** cuida de patches, backup, HA. RDS/Aurora = **AWS** cuida (menos esforço operacional → resposta típica em perguntas "menor sobrecarga operacional").

## 🔑 Resumo para a prova
- **RDS** SQL gerenciado · **Aurora** SQL de alto desempenho (AWS-native) · **DynamoDB** NoSQL serverless · **ElastiCache** cache · **Redshift** DW/analytics · **Neptune** grafo · **DocumentDB** Mongo.
- **Multi-AZ** = HA/failover · **Read Replica** = leitura.
- **DMS** move dados · **SCT** converte esquema.
