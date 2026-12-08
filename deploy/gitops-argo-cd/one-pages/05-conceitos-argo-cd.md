# Conceitos do Argo CD — One Page

## Ideia central

O Argo CD compara o que está **declarado no Git** com o que está **rodando no Kubernetes** e trabalha para deixar os dois **iguais**. Os termos abaixo descrevem as partes desse processo.

```
Git (Target State) ──── compara ──── Cluster (Live State)
        │                                   │
        └──────────  Sync Status  ──────────┘
                   (Synced / OutOfSync)
                          │
                    Sync (aplica)  →  Sync Operation Status  →  Health
```

---

## Glossário

| Termo | O que é |
|-------|---------|
| **Application** | Grupo de recursos que o Argo CD gerencia. Para cada coisa que o Argo CD deve sincronizar do Git para o cluster, eu crio uma Application. Pode ser a minha aplicação ou qualquer outro componente. |
| **Application Source Type** | O tipo de origem da definição da aplicação: Helm, Kustomize, Jsonnet, manifesto YAML puro etc. |
| **Tool** | A ferramenta que gera o manifesto final (Helm, Kustomize...). Quem a executa é o **Repository Server**. |
| **Target State** | O estado **desejado**, declarado no repositório Git. |
| **Live State** | O estado **atual** da aplicação no cluster Kubernetes. |
| **Sync Status** | Diz se o live state bate com o target state. Ex.: `Synced` ou `OutOfSync`. |
| **Sync** | O processo de alterar o ambiente para que ele fique igual ao Git (o live state passa a ser igual ao target state). |
| **Sync Operation Status** | Resultado do sync: deu certo ou falhou. |
| **Refresh** | Compara de novo o Git com o cluster e mostra o estado atual e o que precisa ser feito (há um botão na interface). |
| **Health** | Verificação de saúde: indica se a aplicação está rodando corretamente e pronta para uso. |

---

## Pontos que merecem atenção

- **Application é um CRD.** O Argo CD cria esse Custom Resource Definition no Kubernetes, então a Application é um recurso do cluster como qualquer outro.
- **Application dentro de Application.** É possível criar várias Applications e até aninhá-las (padrão para organizar ambientes maiores).
- **Sync Status ≠ Sync Operation Status.** O primeiro mostra se o ambiente **está** igual ao Git. O segundo mostra se a **última tentativa** de sincronizar deu certo.
- **Sync Status ≠ Health.** Uma aplicação pode estar `Synced` (igual ao Git) e mesmo assim não estar saudável.
- **O Health habilita estratégias de deploy.** Como o Argo CD sabe se a aplicação está saudável, dá para fazer **Blue/Green** e **Canary**, entregando aos poucos e reduzindo o downtime.

---

## Resumo em 3 linhas

1. **Target State** (Git) é o que eu quero; **Live State** (cluster) é o que existe.
2. **Sync Status** mostra a diferença; **Sync** corrige.
3. **Health** confirma que a aplicação funciona depois da mudança.
