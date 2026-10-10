# Recursos de Deploy no Kubernetes

## **Image Pull Policy**

Define quando o kubelet baixa a imagem do container no nó. Configurada em `spec.containers[].imagePullPolicy`. Se não for informada, o padrão é `Always` quando a tag é `latest` (ou ausente) e `IfNotPresent` nos demais casos.

- **Always**: sempre baixa a imagem, mesmo que ela já exista no nó. Garante a versão mais recente da tag.
  - **Quando usar**: tags mutáveis como `latest` ou `dev`, em que a mesma tag pode apontar para conteúdos diferentes ao longo do tempo. Também serve para garantir que o nó valide a permissão de acesso a uma imagem de registry privado a cada start.
- **IfNotPresent**: só baixa se a imagem ainda não existir no nó. Economiza banda e acelera o start.
  - **Quando usar**: tags imutáveis e versionadas (ex.: `1.4.2` ou o hash do commit), que é o cenário típico de produção. Os pods sobem mais rápido e há menos dependência do registry.
- **Never**: nunca baixa a imagem; ela precisa já estar no nó, senão o pod falha (`ErrImageNeverPull`).
  - **Quando usar**: ambientes locais (minikube, kind) em que a imagem foi construída ou carregada direto no nó, sem passar por registry. Também em ambientes isolados, sem acesso à internet, com as imagens pré-carregadas nos nós.

## **Restart Policy**

Define o que o kubelet faz quando um container do pod termina. Configurada em `spec.restartPolicy` e vale para todos os containers do pod. O padrão é `Always`.

- **Always**: sempre reinicia o container, independente do código de saída. Padrão para Deployments e serviços contínuos.
  - **Quando usar**: aplicações que devem ficar no ar o tempo todo, como API, site, worker de fila e banco de dados. Se o processo cair ou for finalizado, volta a subir sozinho.
- **OnFailure**: só reinicia se o container encerrar com erro (código de saída diferente de 0). Comum em Jobs.
  - **Quando usar**: tarefas que precisam terminar com sucesso, como migração de banco, importação de dados ou backup. Se falhar, tenta de novo; se concluir, não roda outra vez.
  - **Observação**: não é aceito em Deployment (nem ReplicaSet); o `apply` retorna erro, pois esses recursos exigem `restartPolicy: Always`.
- **Never**: nunca reinicia o container, mesmo em caso de falha.
  - **Quando usar**: execuções pontuais em que o reinício atrapalharia, como um pod de debug ou teste, ou uma tarefa que não é idempotente (rodar duas vezes causaria efeito duplicado). O pod fica no estado final, e dá para investigar com `kubectl logs`.

## **Command e Args**

Sobrescrevem o comando de inicialização do container. No Docker, por padrão, o container usa o `ENTRYPOINT` e o `CMD` definidos na imagem, mas ambos podem ser sobrescritos na hora de criar o container. O Kubernetes não tem `entrypoint` e `cmd`; o equivalente é `command` e `args`, configurados em `spec.containers[]`.

| Docker       | Kubernetes |
| ------------ | ---------- |
| `ENTRYPOINT` | `command`  |
| `CMD`        | `args`     |

- **command**: substitui o `ENTRYPOINT` da imagem. Define o executável que será rodado.
  - **Quando usar**: quando precisa rodar outro programa com a mesma imagem. Exemplo: uma imagem de aplicação que também traz um script de migração; o `command` aponta para esse script em vez de subir o servidor. Também para abrir um shell (`/bin/sh`) e executar comandos mais elaborados, como criar um arquivo e manter o container vivo com um `sleep` para depois acessá-lo.
- **args**: substitui o `CMD` da imagem. Define os argumentos passados ao comando.
  - **Quando usar**: quando o programa é o mesmo, mas o comportamento muda conforme os parâmetros. Exemplo: a mesma imagem do servidor rodando em porta ou modo diferente (`--port=8080`, `--debug`), ou o mesmo Deployment com argumentos distintos por ambiente (dev, hml e prod).
- Usados em conjunto, `command` define o que executar e `args` define com quais parâmetros. Sempre que quiser alterar o comportamento de inicialização do container, use os dois.

---