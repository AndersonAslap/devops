# Arquitetura do Argo CD — One Page

## Visão geral

O Argo CD é formado por **5 componentes** que rodam dentro do cluster Kubernetes. Cada um tem uma função bem definida.

![Arquitetura do Argo CD](04-arquitetura-argo-cd.svg)

---

## Os componentes

| Componente | Função | Analogia |
|---|---|---|
| **API Server** | Ponto de comunicação com o Argo CD. A **CLI** e a **interface web** falam com ele. | A recepção |
| **Repository Server** | Busca os dados do **repositório Git** e os transforma em **manifesto puro**. | O tradutor |
| **Redis** | Banco em memória que guarda o **cache** dos manifestos gerados, para dar mais performance. | A memória rápida |
| **Application Controller** | Pega os manifestos e **aplica no ambiente**. É quem realmente faz o deploy. | O executor |
| **Dex** | **Autenticação** com sistemas externos, como OpenID/OIDC e LDAP. | O porteiro |

> **Atenção:** o API Server do Argo CD **não é** o API Server do Kubernetes. O do Kubernetes comunica com o cluster. O do Argo CD comunica com o Argo CD.

---

## O que é "transformar em manifesto"?

O Argo CD aceita várias formas de declarar o deploy: **YAML, Jsonnet, Helm e Kustomize**.

O Repository Server pega o Helm, o Kustomize e os demais e os converte em **manifesto Kubernetes puro**. O resultado fica no Redis.

---

## Caminho de um deploy

1. O **Repository Server** lê o repositório Git.
2. Ele gera o manifesto e guarda no **Redis**.
3. O **Application Controller** usa esse manifesto e **aplica no cluster**.

Você acompanha tudo pela **CLI** ou pela **interface web**, sempre através do **API Server**. Se houver login externo, o **Dex** autentica.

---

## Resumo em 3 linhas

1. **API Server** recebe você, **Repository Server** lê o Git, **Redis** guarda o cache.
2. **Application Controller** é quem **aplica** de verdade no cluster.
3. **Dex** só cuida do **login** com sistemas externos.
