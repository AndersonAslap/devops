Quais duas afirmações descrevem corretamente como um AWS Auto Scaling group muda capacidade? (Selecione DUAS.) (ERREI)

* Alternativas

A
Um Auto Scaling group escala para cima atualizando para um tamanho de instância EC2 mais poderoso quando a demanda sobe


B
Um Auto Scaling group escala para baixo reduzindo a contagem de instâncias EC2 quando a demanda cai


C
Um Auto Scaling group escala out lançando instâncias EC2 adicionais quando a demanda sobe


D
Um Auto Scaling group escala para baixo voltando para um tamanho de instância EC2 menos poderoso quando a demanda cai


E
Um Auto Scaling group escala in encerrando instâncias EC2 quando a demanda cai

* Respostas

CORRECT - “Scale out” significa aumentar o número de instâncias no group. Quando a demanda sobe, um Auto Scaling group lança instâncias EC2 adicionais contra o launch template do group para adicionar capacidade horizontalmente.

CORRECT - “Scale in” significa diminuir o número de instâncias no group. Quando a demanda cai, um Auto Scaling group encerra instâncias para reduzir capacidade horizontalmente, que é a contraparte do scale-out.

INCORRECT - Mudar o tamanho da instância (scale up) é escalonamento vertical. Os Auto Scaling groups não redimensionam a instância automaticamente. Eles mudam a contagem em vez disso.

INCORRECT - O termo correto para reduzir a contagem de instâncias é “scale in”, não “scale down”. Scale down refere-se a reduzir o tamanho da instância.

INCORRECT - Um Auto Scaling group não rebaixa o tamanho da instância por si só. Mudar o tamanho é escalonamento vertical e é tratado separadamente.

* A regra
Out e in contam máquinas. Up e down mudam o tamanho de uma máquina só. O Auto Scaling group faz apenas o tipo que conta, e a prova cobra o vocabulário no mesmo nível do mecanismo.

* Como funciona
O grupo guarda um launch template, um mínimo, um máximo e uma contagem desejada. Uma política fica de olho numa métrica, por exemplo a carga média de processador. Quando a métrica passa do limite, a contagem desejada sobe, o grupo lança instâncias novas a partir do template e as registra no load balancer. Quando a métrica volta a cair, a contagem desejada abaixa e o grupo encerra instâncias até bater com o número. Em nenhum momento disso a instância individual muda, porque o tipo escrito no template é o tipo que toda instância recebe no nascimento.

* A armadilha
As duas opções de tamanho atraem porque subir e descer são as palavras que todo mundo usa na conversa, e redimensionar é mesmo um jeito legítimo de ganhar capacidade. Mas aquilo é escala vertical, envolve parar a instância e trocar o tipo dela, e política de escala nenhuma faz isso sozinha. A mais perigosa da dupla é a que usa scale down para contagem de instância, porque o comportamento descrito está correto e o que está errado é só o nome associado a ele.

* No dia da prova
Mais instâncias ou menos instâncias é out e in. O ponto de virada é se a frase mexe na contagem ou na máquina. Se o número de instâncias mudou, as palavras certas são out e in, não importa o que a frase afirme. Se o que mudou foi o tipo da instância, é up e down.

* Guarde assim
Out e in contam as caixas. Up e down trocam a caixa por uma maior. O Auto Scaling group só conta.

[Documentação](https://docs.aws.amazon.com/autoscaling/ec2/userguide/scaling-overview.html)

---

Nomeie o serviço totalmente gerenciado de integração contínua cuja função é compilar código-fonte, executar suítes de teste e produzir artefatos de build prontos para implantação. (ACERTEI)

* Alternativas

A
AWS CodeDeploy


B
AWS CodeBuild


C
AWS CodePipeline


D
AWS CodeArtifact

* Respostas

CORRECT - O AWS CodeBuild é um serviço gerenciado de integração contínua. Busca o código-fonte em um repositório, executa os comandos de build definidos no buildspec.yml (compilar, testar, empacotar) e produz artefatos de build que ferramentas downstream (CodeDeploy, CodePipeline, ECR) consomem. O CodeBuild escala a computação de build automaticamente e cobra por minuto de tempo de build, então não há servidores de build para gerenciar. “Compilar código-fonte, executar testes, produzir pacotes” é o papel central do CodeBuild.

INCORRECT - O AWS CodeDeploy automatiza implantações de artefatos já construídos para EC2, Lambda, ECS e servidores on-premises. É o estágio de CD, não o de CI.

INCORRECT - O AWS CodePipeline é um orquestrador de fluxo de trabalho. Encadeia estágios (source, build, test, deploy, approval), mas não compila código por si só. Invoca o CodeBuild ou outros serviços para isso.

INCORRECT - O AWS CodeArtifact é um repositório gerenciado de pacotes para artefatos como Maven, npm, PyPI, NuGet e outros. Armazena artefatos, mas não os constrói.

* A regra
Uma esteira de entrega tem quatro trabalhos e um serviço para cada um. Virar código em pacote, levar o pacote até os alvos, ordenar os estágios e guardar os pacotes são quatro produtos diferentes.

* Como funciona
O AWS CodeBuild busca o código no repositório, roda os comandos que o arquivo de build declara e deixa um artefato no final. Compilação, teste unitário, análise estática e empacotamento acontecem todos dentro desse mesmo passo, numa capacidade que o serviço levanta só para aquela execução e desliga logo depois. Por isso nada fica parado entre um commit e outro, e a conta fecha por minuto de build. O artefato vira a entrada do serviço que faz o deploy, e é aí que a participação do CodeBuild termina.

* A armadilha
O orquestrador é o que mais engana, porque é ele que todo mundo imagina quando ouve a palavra pipeline e ele aparece em todo desenho desse fluxo. Mas o papel dele é organizar os estágios e chamar outro serviço dentro de cada um, ou seja, ele manda fazer o build, não o executa. O serviço de implantação leva um artefato que já existe até os alvos, então ele entra depois. E o repositório de pacotes guarda artefato para quem for consumir, nunca produz artefato nenhum.

* No dia da prova
Compilar, rodar teste e produzir artefato aponta para o serviço de build. O ponto de virada é o verbo do enunciado. Produzir o pacote é build. Ordenar os estágios é orquestração. Instalar o pacote na máquina é implantação, e aí quem responde é outro serviço.

* Guarde assim
O pipeline decide a ordem. Alguma coisa dentro dele ainda precisa compilar o código.

[Documentação](https://docs.aws.amazon.com/codebuild/latest/userguide/welcome.html)