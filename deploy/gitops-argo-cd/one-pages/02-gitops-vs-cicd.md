# GitOps vs. Pipeline CI/CD — One Page

## A dúvida comum

> "GitOps vai substituir minhas pipelines de CI/CD?"

**Não.** Os dois trabalham **juntos**. O GitOps só muda o **último passo** da pipeline: o CD.

---

## Ilustração

![Comparação entre CI/CD tradicional e CI/CD com GitOps](02-gitops-vs-cicd.svg)

---

## 1) CI/CD tradicional (push)

1. O **dev** faz commit no repositório Git.
2. O commit dispara a **pipeline de CI**: testes, validação, qualidade.
3. Se tudo passar, ela gera uma **release** (aqui, uma imagem Docker).
4. A **pipeline de CD** faz o **deploy direto** no Kubernetes.

**Desvantagens**
- Para conferir se o ambiente ainda bate com o Git, preciso **rodar a pipeline de novo**.
- As **credenciais do cluster** ficam na ferramenta de pipeline.

---

## 2) CI/CD com GitOps (pull)

Os passos 1 a 3 são **iguais**. O que muda é o CD:

4. A pipeline **não fala mais com o cluster**. Ela só **atualiza o repositório Git** com as informações do deploy, por exemplo a nova tag da imagem no manifesto.
5. O **agente GitOps (Argo CD)**, que roda **dentro do cluster**, faz **pull** do repositório e aplica as mudanças.
6. Ele repete essa verificação **continuamente**.

---

## Comparação rápida

| | CI/CD tradicional | CI/CD + GitOps |
|---|---|---|
| Quem faz o deploy? | A pipeline de CD | O agente (Argo CD) |
| Modelo | **Push**: a pipeline empurra | **Pull**: o agente puxa |
| Credenciais do cluster | Na ferramenta de pipeline | Dentro do próprio cluster |
| Verificação do ambiente | Só quando a pipeline roda | Contínua |
| Alguém alterou o cluster à mão? | Ninguém percebe | O agente corrige |

---

## Resumo em 3 linhas

1. **GitOps não substitui o CI/CD.** Ele complementa.
2. A pipeline deixa de aplicar no cluster e **só atualiza o Git**.
3. O **Argo CD** lê o Git e aplica no Kubernetes, sempre.

**Próximo passo:** conhecer as ferramentas que fazem o papel de agente GitOps.
