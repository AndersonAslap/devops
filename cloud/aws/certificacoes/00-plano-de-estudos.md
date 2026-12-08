# 📅 Plano de Estudos — 9 semanas (início 07/out → prova em dezembro)

Ritmo sugerido: **1h–1h30 por dia, 5 dias/semana** (≈ 45–60h no total). Ajuste conforme sua experiência.

```mermaid
gantt
    title Cronograma CLF-C02
    dateFormat  YYYY-MM-DD
    axisFormat  %d/%m
    section Fundamentos
    Visão da prova + Conceitos de nuvem   :a1, 2026-10-07, 7d
    Segurança e conformidade              :a2, after a1, 10d
    section Serviços
    Computação + Armazenamento            :b1, after a2, 10d
    Banco de dados + Redes                :b2, after b1, 8d
    Outros serviços                       :b3, after b2, 7d
    section Custos e revisão
    Preços, billing e suporte             :c1, after b3, 6d
    Flashcards + Simulados                :c2, after c1, 10d
    Revisão final e prova                 :c3, after c2, 7d
```

## Semana a semana

| Semana | Foco | Tarefas | Prática (Free Tier) |
|--------|------|---------|---------------------|
| 1 | Prova + Conceitos de nuvem | Ler cap. 01 e 02. Decorar 6 vantagens, 6 pilares, CAF, 7 Rs | Criar conta AWS, ativar MFA no root, criar Budget de US$ 5 |
| 2 | Segurança (parte 1) | Cap. 03: responsabilidade compartilhada, IAM | Criar usuário IAM, grupo, política, role |
| 3 | Segurança (parte 2) | Serviços: GuardDuty, Inspector, Shield, WAF, KMS, Macie… | Ver CloudTrail e Trusted Advisor |
| 4 | Computação + Armazenamento | Cap. 04 e 05 | Subir EC2 t2/t3.micro, bucket S3 com versionamento e lifecycle |
| 5 | Banco de dados + Redes | Cap. 06 e 07 | Criar VPC (assistente), tabela DynamoDB |
| 6 | Outros serviços | Cap. 08 | Lambda "hello world", SNS + SQS simples |
| 7 | Preços, billing, suporte | Cap. 09 | Cost Explorer, Pricing Calculator |
| 8 | Revisão ativa | Cheat sheet + flashcards todos os dias; **simulado 1** | Refazer tópicos fracos |
| 9 | Reta final | **Simulado 2** + simulados oficiais (Skill Builder); revisar erros | Descanso na véspera |

## ✅ Checklist de prontidão

- [ ] Sei explicar o modelo de responsabilidade compartilhada com 3 exemplos de cada lado
- [ ] Sei diferenciar Region / AZ / Edge Location
- [ ] Decoro os 6 pilares do Well-Architected e as 6 vantagens da nuvem
- [ ] Sei escolher a classe de armazenamento S3 certa para cada cenário
- [ ] Sei escolher a opção de compra do EC2 (On-Demand, Reserved, Savings Plans, Spot, Dedicated)
- [ ] Diferencio Security Group × NACL, IAM User × Role × Group × Policy
- [ ] Sei qual serviço usar para: DDoS, vulnerabilidades, ameaças, dados sensíveis, auditoria de API, métricas
- [ ] Conheço os planos de suporte e o que cada um oferece
- [ ] Sei as ferramentas de custo: Cost Explorer, Budgets, CUR, Pricing Calculator, Tags
- [ ] Acertei ≥ 80% em 2 simulados diferentes

## 🗓️ Marcando a prova

- Agende em <https://aws.training> (Pearson VUE — presencial ou online com proctor).
- Agende com **3–4 semanas de antecedência** para garantir data/horário em dezembro.
- Falantes não nativos de inglês podem solicitar **+30 minutos** (*ESL accommodation*) ao agendar — vale pedir se a prova for em inglês.
- Leve documento com foto válido; no online, prepare ambiente limpo, webcam e teste o sistema antes.

## 🧠 Técnicas de estudo

- **Recordação ativa**: esconda a resposta dos flashcards e responda em voz alta.
- **Espaçamento**: revise erros em 1 dia, 3 dias, 7 dias.
- **Desenhe**: refaça os diagramas deste material no papel (VPC, S3 classes, responsabilidade compartilhada).
- **Eliminação**: na prova, descarte as 2 alternativas absurdas e escolha entre as restantes pela palavra‑chave do enunciado (*mais barato*, *menor esforço operacional*, *altamente disponível*).
