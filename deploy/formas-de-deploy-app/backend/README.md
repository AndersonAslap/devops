# ⚙️ Backend — Formas de Deploy

> Esta seção cobre **3 estilos de arquitetura** × **6 formas de deploy** = **18 cenários**, cada um com um documento de **como fazer** e outro de **quando usar, quando não usar e trade-offs**.

![Estilos de arquitetura](estilos-arquiteturais.svg)

| Estilo | O que é | Comece por |
|---|---|---|
| 🧱 **Monolito** | Uma aplicação, um deploy, um banco | [monolito/README.md](monolito/README.md) |
| 🔀 **Distribuído** | API + fila + workers + scheduler, mesmo código-base, escala por papel | [distribuido/README.md](distribuido/README.md) |
| 🧩 **Microsserviços** | Serviços independentes por domínio, banco por serviço, deploy independente | [microsservicos/README.md](microsservicos/README.md) |

**Plataformas em cada estilo:** 🖥️ EC2 · 🗄️ VM · ☸️ EKS · 📦 Container gerenciado (ECS Fargate/App Runner) · λ Serverless · 🟩 NGINX

🧭 Na dúvida, use o [**Guia de Decisão do Backend**](GUIA-DE-DECISAO.md).
