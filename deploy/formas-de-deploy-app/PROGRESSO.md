# 📍 Progresso da Construção do Material

> Documento atualizado pelo próprio Claude a cada etapa concluída.
> Legenda: ✅ concluído · 🔄 em andamento · ⏳ pendente

**Última atualização:** 2026-10-14 — ✅ Concluído (todas as etapas)

## Etapas

| # | Etapa | Status |
|---|-------|--------|
| 1 | Estrutura de diretórios + este documento de progresso | ✅ |
| 2 | Gerador de diagramas SVG (ícones de cloud) em `_ferramentas/` | ✅ |
| 3 | Diagramas de arquitetura (25 desenhos + 2 visões gerais) | ✅ |
| 4 | Backend › Monolito (EC2, VM, EKS, Container Gerenciado, Serverless, NGINX) | ✅ |
| 5 | Backend › Distribuído (EC2, VM, EKS, Container Gerenciado, Serverless, NGINX) | ✅ |
| 6 | Backend › Microsserviços (EC2, VM, EKS, Container Gerenciado, Serverless, NGINX) | ✅ |
| 7 | Frontend › Monolito (EC2, VM, NGINX, CloudFront, S3, Containers, Container Gerenciado) | ✅ |
| 8 | Guias de decisão (backend e frontend) | ✅ |
| 9 | README.md e CLAUDE.md da raiz | ✅ |
| 10 | Revisão final (links, diagramas, consistência) | ✅ |

## Diário

- **Etapa 1** — Criados `backend/{monolito,distribuido,microsservicos}/{ec2,vm,eks,container-gerenciado,serverless,nginx}` e `frontend/monolito/{ec2,vm,nginx,cloudfront,s3,containers,container-gerenciado}`.
- **Etapa 2** — `_ferramentas/svgkit.py`: mini-biblioteca sem dependências que desenha ícones no padrão de cores AWS (compute laranja, rede roxo, storage verde, banco magenta, integração rosa, segurança vermelho), grupos (Cloud, Região, VPC, AZ, subnets, cluster) e setas com passos numerados.
- **Etapa 3** — `_ferramentas/diagramas.py` gera 27 SVGs (`arquitetura.svg` em cada pasta + `backend/estilos-arquiteturais.svg` + `frontend/monolito/mapa-de-deploy.svg`). Todos revisados visualmente via PNG e ajustados para evitar sobreposição.
- **Etapa 4** — `backend/monolito/README.md` (visão geral + comparativo + árvore de decisão) e, em cada uma das 6 pastas, `README.md` (como funciona + passo a passo com comandos/config) e `QUANDO-USAR.md` (quando usar, quando não usar, trade-offs, notas, quadrante, custos, sinais de migração).
- **Etapa 5** — `backend/distribuido/README.md` (definição, regras de processamento assíncrono, comparativo) + 12 documentos (API + fila + workers + scheduler em cada plataforma: ASG por fila, RabbitMQ/Patroni, KEDA/Karpenter, ECS step scaling, Lambda+SQS+Step Functions, NGINX+Keepalived).
- **Etapa 6** — `backend/microsservicos/README.md` (peças, padrões: saga, outbox, circuit breaker) + 12 documentos (ASG por serviço + Cloud Map + SNS/SQS; Consul + Kafka + Kong/Nomad; EKS com mesh, Gateway API, Argo CD/Rollouts; ECS Service Connect + API Gateway/VPC Link + EventBridge; stacks serverless por serviço + Pipes + sagas; NGINX como API Gateway com auth_request, rate limit e canary).
- **Etapa 7** — `frontend/README.md`, `frontend/monolito/README.md` (estático × SSR, cache, fallback de SPA, config em runtime, CORS × mesma origem, árvore de decisão) + 14 documentos (S3 website, CloudFront+S3 com OAC/Functions/behaviors, NGINX de referência, VM com releases+symlink, EC2+ALB+CodeDeploy, Docker multi-stage+Traefik, ECS Fargate/App Runner para SSR).
- **Etapa 8** — `backend/GUIA-DE-DECISAO.md` (estilo → plataforma, matriz estilo × plataforma com links, responsabilidades por camada) e `frontend/GUIA-DE-DECISAO.md` (estático × SSR, matriz de adequação, checklist universal). Criado também `backend/README.md`.
- **Etapa 9** — `README.md` da raiz (propósito, índice completo, TL;DR, convenções, legenda de cores, como regerar diagramas) e `CLAUDE.md` (estrutura obrigatória, seções de cada documento, como editar diagramas, estilo de escrita, checklist para novos cenários).
- **Etapa 10** — Revisão: todos os links relativos e âncoras verificados; os **123 blocos Mermaid** validados com o parser oficial do Mermaid (4 erros corrigidos: `;` em diagramas de sequência e `:` em rótulos de quadrante); os 27 SVGs validados como XML e revisados visualmente em PNG (rotas de setas ajustadas para não cruzar rótulos).

## Resultado

| Item | Quantidade |
|---|---|
| Cenários de deploy (pastas) | 25 (18 backend + 7 frontend) |
| Documentos "como fazer" (`README.md` por cenário) | 25 |
| Documentos "quando usar / trade-offs" (`QUANDO-USAR.md`) | 25 |
| Diagramas de arquitetura SVG | 27 |
| Diagramas Mermaid nos documentos | 123 |
| Visões gerais e guias | 9 (`README.md`, `CLAUDE.md`, guias de decisão, READMEs de área/estilo) |
