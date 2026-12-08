# 🗄️ 05 · Armazenamento (Domínio 3)

```mermaid
graph TD
    ST[Armazenamento AWS] --> OBJ[Objetos<br/>S3 • Glacier]
    ST --> BLK[Bloco<br/>EBS • Instance Store]
    ST --> FIL[Arquivos<br/>EFS • FSx]
    ST --> HYB[Híbrido / Transferência<br/>Storage Gateway • DataSync • Transfer Family • Snow]
    ST --> BKP[Backup<br/>AWS Backup]
```

| Tipo | Serviço | Analogia | Acesso |
|------|---------|----------|--------|
| **Objeto** | S3 | "Dropbox" via HTTP/API | Pela internet/API, sem montar |
| **Bloco** | EBS | **Disco rígido** da instância | Anexado a **uma** EC2 (mesma AZ) |
| **Arquivo** | EFS / FSx | **Pasta de rede** compartilhada | Montado por **muitas** instâncias |

## 1. Amazon S3 (Simple Storage Service)

- Armazenamento de **objetos** (até **5 TB** por objeto) em **buckets** (nome **globalmente único**, criado em uma **Região**).
- **Durabilidade 99,999999999% (11 noves)**; disponibilidade varia por classe.
- Escalabilidade praticamente ilimitada.
- Casos de uso: backup, data lake, site estático, mídia, arquivos de log.
- **Block Public Access** ativo por padrão em buckets novos.

### Classes de armazenamento (decorar!)

| Classe | Acesso | Custo | Recuperação | Uso |
|--------|--------|-------|-------------|-----|
| **S3 Standard** | Frequente | $$$ | Ms | Dados ativos, uso geral |
| **S3 Intelligent-Tiering** | **Desconhecido/mutável** | $$ + taxa de monitoramento | Ms | Move automaticamente entre camadas |
| **S3 Standard-IA** | Infrequente | $$ (+ taxa de recuperação) | Ms | Backups acessados raramente, mas precisa de acesso rápido; ≥ 3 AZs |
| **S3 One Zone-IA** | Infrequente | $ | Ms | Dados recriáveis; **1 AZ só** (perde se a AZ cair) |
| **S3 Glacier Instant Retrieval** | Raro (trimestral) | $ | **Ms** | Arquivo com acesso imediato |
| **S3 Glacier Flexible Retrieval** | Arquivo | ¢ | Minutos a horas | Arquivos (backup, mídia) |
| **S3 Glacier Deep Archive** | Arquivo longo prazo | **¢ (mais barato)** | **12–48 h** | Retenção 7–10 anos (conformidade) |

```
Custo de armazenamento:   Standard ▶ IA ▶ Glacier IR ▶ Glacier FR ▶ Deep Archive
                           $$$$        $$$     $$           $            ¢
Tempo de recuperação:      ms          ms      ms           min-horas    12-48h
```

### Recursos do S3
| Recurso | Função |
|---------|--------|
| **Versionamento** | Mantém versões; protege contra exclusão/sobrescrita acidental |
| **Lifecycle policies** | Move objetos entre classes / expira automaticamente após X dias |
| **Replicação (CRR/SRR)** | Cross-Region / Same-Region; exige versionamento |
| **Criptografia** | SSE-S3 (padrão), SSE-KMS, SSE-C; em trânsito via TLS |
| **Bucket policy / ACL / IAM** | Controle de acesso |
| **Presigned URL** | Acesso temporário a objeto privado |
| **Static website hosting** | Hospedagem de site estático |
| **Object Lock / Glacier Vault Lock** | **WORM** (write once, read many) — conformidade |
| **S3 Transfer Acceleration** | Upload mais rápido via edge locations |
| **Multipart upload** | Para objetos grandes (recomendado > 100 MB; obrigatório > 5 GB) |
| **S3 Access Points / Storage Lens / Batch Operations** | Gestão em escala / visibilidade |

## 2. Amazon EBS (Elastic Block Store)

- **Volume de bloco persistente** para EC2.
- Vinculado a **uma AZ**; anexado a (normalmente) **uma instância** por vez.
- Persiste independentemente da instância (configurável).
- **Snapshots**: backups incrementais armazenados no **S3** (gerenciados pela AWS); podem ser copiados entre Regiões/AZs.
- Tipos: **gp3/gp2** (SSD uso geral), **io2/io1** (SSD IOPS provisionado, BD críticos), **st1** (HDD otimizado p/ throughput), **sc1** (HDD frio).
- Criptografia via KMS.
- **Data Lifecycle Manager** automatiza snapshots.

### EBS × Instance Store
| | EBS | Instance Store |
|---|---|---|
| Persistência | **Persistente** | **Efêmero** (perde ao parar/terminar) |
| Local | Rede | Disco físico no host |
| Desempenho | Alto | **Muito alto** (I/O local) |
| Uso | SO, BD | Cache, buffers, dados temporários |

## 3. Sistemas de arquivos

| Serviço | Descrição |
|---------|-----------|
| **Amazon EFS** | **NFS** gerenciado para **Linux**; **multi-AZ**, escala automática, compartilhado por milhares de instâncias; paga pelo que usa |
| **Amazon FSx for Windows File Server** | SMB nativo (Active Directory) |
| **FSx for Lustre** | Alto desempenho (HPC, ML), integra S3 |
| **FSx for NetApp ONTAP / OpenZFS** | Compatibilidade com esses ecossistemas |

## 4. Híbrido e migração de dados

| Serviço | O que faz |
|---------|-----------|
| **AWS Storage Gateway** | Conecta on-premises ao armazenamento AWS (File, Volume, Tape Gateway) — **híbrido** |
| **AWS DataSync** | Automatiza/acelera **transferência online** entre on-prem e AWS (NFS/SMB → S3/EFS/FSx) |
| **AWS Transfer Family** | SFTP/FTPS/FTP gerenciado para S3/EFS |
| **AWS Snow Family** | Transferência **offline** física |
| **AWS Backup** | Backup **centralizado** e automatizado (EBS, RDS, DynamoDB, EFS, FSx…) com políticas |
| **AWS Elastic Disaster Recovery** | Recuperação de desastres de servidores |

### Snow Family

| Dispositivo | Capacidade aprox. | Uso |
|-------------|-------------------|-----|
| **Snowcone** | 8–14 TB | Pequeno, portátil, edge |
| **Snowball Edge** (Storage / Compute Optimized) | ~80–210 TB | Terabytes → petabytes; edge computing |
| **Snowmobile** | até 100 PB | **Exabytes**, caminhão (*descontinuado, mas pode aparecer em material antigo*) |

**Regra de bolso:** se transferir pela rede levaria **semanas+**, use Snow.

## Quando usar o quê?

| Cenário | Resposta |
|---------|----------|
| Guardar fotos/vídeos/backups baratos e duráveis | S3 |
| Arquivo 10 anos, mais barato possível | **S3 Glacier Deep Archive** |
| Padrão de acesso imprevisível | **S3 Intelligent-Tiering** |
| Disco de uma EC2 | EBS |
| Pasta compartilhada Linux por várias EC2 | EFS |
| Compartilhar arquivos Windows (SMB, AD) | FSx for Windows |
| Migrar 100 TB sem banda | Snowball Edge |
| Tape virtual / cache local de arquivos para AWS | Storage Gateway |
| Backup centralizado multiserviço | AWS Backup |
| Proteção contra exclusão acidental no S3 | Versionamento (+ MFA Delete) |

## 🔑 Resumo para a prova
- **S3**: objeto, 11 noves, classes por frequência de acesso. **Glacier Deep Archive = mais barato/mais lento.**
- **EBS** = bloco, 1 AZ. **EFS** = arquivo, multi-AZ, Linux. **Instance store** = efêmero.
- **Snow** = offline. **DataSync** = online. **Storage Gateway** = híbrido.
