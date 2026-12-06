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

## **Self Healing**

Probes são verificações que o Kubernetes faz periodicamente no container para saber como ele está. Conforme o resultado, o próprio Kubernetes toma uma atitude (reiniciar, tirar do tráfego etc.), e é isso que chamamos de autocura.

- **Liveness Probes**: checa se a aplicação ainda está viva. Se falhar várias vezes seguidas, o Kubernetes **reinicia o container**.
  - **Quando usar**: quando a aplicação pode travar sem morrer. Exemplo: o processo continua rodando, mas entrou em deadlock ou parou de responder. Sem a liveness, o Kubernetes acha que está tudo certo, porque o processo existe.
  - Analogia: o médico checando se o paciente tem pulso; se não tem, reanima (reinicia).
- **Readiness Probes**: checa se a aplicação está pronta para receber tráfego. Se falhar, o Kubernetes **não reinicia nada**, apenas **tira o Pod do Service** até ele voltar a ficar pronto.
  - **Quando usar**: quando a aplicação demora para carregar (cache, conexão com banco, migrations) e não deve receber usuários antes disso; quando ela fica temporariamente indisponível ou sobrecarregada e precisa sair da rotação para se recuperar; e em rolling updates, para que a nova versão só receba tráfego quando estiver realmente pronta.
  - Analogia: a placa "aberto/fechado" na porta da loja; a loja está viva, mas pode estar arrumando as prateleiras.
- **Startup Probes**: checa se a aplicação **terminou de iniciar**. Enquanto não passar, a liveness e a readiness ficam desativadas. Depois de passar uma vez, ela sai de cena e as outras assumem.
  - **Quando usar**: em aplicações lentas para iniciar (ex.: Java/Spring grandes, apps que carregam muitos dados). Sem a startup, a liveness poderia falhar durante a inicialização e reiniciar o container em loop, sem nunca deixá-lo subir.
  - Analogia: dar tempo para a pessoa acordar e se arrumar antes de começar a cobrar que ela trabalhe.

| Probe | Pergunta | Se falhar | Use quando |
|---|---|---|---|
| **Liveness** | Está vivo? | Reinicia o container | A app pode travar sem cair |
| **Readiness** | Está pronto para atender? | Tira do tráfego (sem reiniciar) | A app demora a ficar pronta ou fica indisponível às vezes |
| **Startup** | Já terminou de iniciar? | Reinicia, se estourar o limite de tentativas | A app demora muito para subir |

- **Ordem de atuação**: a startup roda primeiro e as outras duas esperam; quando ela passa, liveness e readiness rodam em paralelo pelo resto da vida do Pod.
- **Formas de checar**: `httpGet` (chama uma URL), `tcpSocket` (tenta abrir uma porta) ou `exec` (roda um comando dentro do container).

Exemplo:

```yaml
containers:
  - name: app
    image: minha-app:1.0
    startupProbe:
      httpGet:
        path: /health
        port: 8080
      failureThreshold: 30   # até 30 tentativas
      periodSeconds: 10      # a cada 10s = até 300s para subir
    livenessProbe:
      httpGet:
        path: /health
        port: 8080
      periodSeconds: 10
      failureThreshold: 3    # 3 falhas seguidas = reinicia
    readinessProbe:
      httpGet:
        path: /ready
        port: 8080
      periodSeconds: 5
```

---

## **Labels e Annotations**

Os dois são pares **chave-valor** declarados em `metadata` de qualquer objeto do Kubernetes. Parecem iguais, mas servem a propósitos diferentes.

### Labels

- **O que é**: etiquetas que **caracterizam e marcam** o objeto (ex.: `app`, `env`, `tier`, `version`).
- **Para que serve**: é por elas que **um objeto encontra e interage com outro**. O ReplicaSet/Deployment usa o `selector` para achar os Pods, e o Service usa o `selector` para saber quais Pods expor.
- **Quando usar**:
  - Sempre que um objeto precisar selecionar outro (Deployment → Pods, Service → Pods).
  - Para organizar e filtrar recursos (por ambiente, aplicação, time, versão).
  - Para consultar com `kubectl`: `kubectl get pods -l app=simulador-do-caos`.
- **Como usar**:

```yaml
metadata:
  name: simulador-do-caos
  labels:
    app: simulador-do-caos
    env: producao
```

Selecionando pelo label (no Service ou no Deployment):

```yaml
spec:
  selector:
    app: simulador-do-caos   # precisa bater com a label do Pod
```

### Annotations

- **O que é**: também são chave-valor, mas **não servem para um objeto selecionar outro**. Guardam informações adicionais e **metadados não identificadores** do objeto.
- **Para que serve**: descrever o objeto (responsável, link de documentação, commit, contato) e, principalmente, **configurar ferramentas e soluções** que rodam no cluster. Exemplo: o **NGINX Ingress Controller** lê annotations para definir como se comportar.
- **Quando usar**:
  - Quando uma ferramenta/controller exige configuração via annotation (Ingress, cert-manager, Prometheus etc.).
  - Para registrar informação útil para humanos ou automações (autor, versão do build, link do repositório, descrição).
  - **Não** use para algo que precise ser filtrado ou selecionado; para isso use label.
- **Como usar**:

```yaml
metadata:
  name: simulador-do-caos
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
    contato: "time-devops@empresa.com"
    documentacao: "https://wiki.empresa.com/simulador-do-caos"
```

### Diferença rápida

| | Labels | Annotations |
|---|---|---|
| **Função** | Identificar e agrupar objetos | Guardar informação extra / configurar ferramentas |
| **Usadas em `selector`?** | Sim | Não |
| **Filtráveis com `kubectl -l`?** | Sim | Não |
| **Exemplo típico** | `app: api`, `env: prod` | Configuração do Nginx Ingress, link de documentação |

> Resumindo: **label** é para o Kubernetes e os objetos se encontrarem; **annotation** é para guardar informação e configurar soluções.

### Documentação oficial

- [Labels recomendadas (common labels)](https://kubernetes.io/docs/concepts/overview/working-with-objects/common-labels/)
- [Annotations](https://kubernetes.io/docs/concepts/overview/working-with-objects/annotations/)