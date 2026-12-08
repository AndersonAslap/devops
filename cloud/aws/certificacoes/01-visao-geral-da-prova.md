# 📝 Visão Geral da Prova CLF-C02

## Formato

| Item | Detalhe |
|------|---------|
| Código | **CLF-C02** (substituiu a CLF-C01) |
| Nível | Foundational |
| Questões | **65** (50 pontuadas + 15 não pontuadas, indistinguíveis) |
| Tempo | **90 minutos** |
| Nota para aprovar | **700 / 1000** (escala 100–1000) |
| Tipos | Múltipla escolha (1 correta de 4) e múltipla resposta (2+ corretas de 5+) |
| Custo | US$ 100 (confira; pode haver vouchers/descontos) |
| Validade | 3 anos |
| Idiomas | Inglês, Português (Brasil), entre outros |
| Penalidade por erro | **Não há** — nunca deixe em branco |

> Quem tira o Cloud Practitioner pode ganhar **50% de desconto** na próxima prova AWS (benefício da própria AWS — confira no portal da certificação).

## Domínios e pesos

```mermaid
pie showData
    title Peso dos domínios (%)
    "1 · Conceitos de nuvem" : 24
    "2 · Segurança e conformidade" : 30
    "3 · Tecnologia e serviços" : 34
    "4 · Cobrança, preços e suporte" : 12
```

| Domínio | Peso | O que cai |
|---------|------|-----------|
| 1. Conceitos de nuvem | 24% | Valor da nuvem, 6 vantagens, Well-Architected, CAF, estratégias de migração, economia de custos |
| 2. Segurança e conformidade | 30% | Responsabilidade compartilhada, IAM, serviços de segurança, conformidade, Artifact |
| 3. Tecnologia e serviços | 34% | Infra global, computação, bancos, redes, armazenamento, IA/ML, analytics, integração |
| 4. Cobrança, preços e suporte | 12% | Modelos de preço, Organizations, tags, Cost Explorer, planos de suporte |

## Estratégia de prova

1. **Primeira passada** (~60 min): responda o que sabe; marque dúvidas para revisão.
2. **Segunda passada** (~25 min): volte nas marcadas.
3. Reserve 5 min no fim para conferir se não deixou nada em branco.
4. ~1,4 min por questão — não gaste 5 min em uma só.

### Palavras‑chave → resposta provável

| Se o enunciado diz... | Pense em... |
|-----------------------|-------------|
| "menor custo", cargas tolerantes a interrupção | **Spot** |
| carga previsível por 1–3 anos | **Reserved / Savings Plans** |
| imprevisível, curto prazo | **On-Demand** |
| "sem gerenciar servidores" | **Lambda / Fargate / serverless** |
| "alta disponibilidade" | **Multi-AZ** |
| "menor latência para usuários globais" | **CloudFront / Edge / Global Accelerator** |
| "recuperação de desastres", "resiliência regional" | **Multi-Region** |
| "auditar chamadas de API" | **CloudTrail** |
| "monitorar métricas/logs/alarmes" | **CloudWatch** |
| "recomendações de boas práticas" | **Trusted Advisor** |
| "relatórios de conformidade" | **AWS Artifact** |
| "princípio do menor privilégio" | **IAM policies mínimas** |
| "dados sensíveis (PII) em S3" | **Macie** |
| "ameaças / atividade maliciosa" | **GuardDuty** |
| "vulnerabilidades em EC2/containers/Lambda" | **Inspector** |
| "DDoS" | **Shield** (Advanced + WAF) |
| "chaves de criptografia" | **KMS** (CloudHSM se hardware dedicado) |
| "segredos / rotação de senhas" | **Secrets Manager** |
| "desacoplar componentes" | **SQS / SNS / EventBridge** |
| "migrar petabytes offline" | **Snow Family** |
| "conexão dedicada privada com on-premises" | **Direct Connect** |
| "orçamento / alerta de gasto" | **AWS Budgets** |
| "analisar gastos históricos" | **Cost Explorer** |
| "estimar custo antes de usar" | **Pricing Calculator** |

## Fontes oficiais gratuitas

- Exam Guide (PDF) e Sample Questions: página da certificação na AWS
- AWS Skill Builder → *Exam Prep Standard Course: AWS Certified Cloud Practitioner (CLF-C02)*
- *AWS Cloud Practitioner Essentials* (curso digital gratuito)
- Whitepaper: *Overview of Amazon Web Services*, *AWS Well-Architected Framework*, *How AWS Pricing Works*
