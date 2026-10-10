# Dúvidas de Kubernetes

Perguntas que surgem durante os estudos, cada uma respondida em um arquivo próprio, com explicação completa e diagramas.

## Índice

| #   | Dúvida                                              | Módulo de origem                                         | Tags                          |
| --- | --------------------------------------------------- | -------------------------------------------------------- | ----------------------------- |
| 001 | [Onde as imagens ficam salvas?](001-onde-as-imagens-ficam-salvas.md) | [03-recursos-de-deploy-no-k8s](../03-recursos-de-deploy-no-k8s) | imagem, registry, containerd, kubelet |

## Como adicionar uma nova dúvida

1. Copie o [`_modelo.md`](_modelo.md) para `NNN-titulo-em-kebab-case.md`, usando o próximo número livre (`002-`, `003-`…).
2. Preencha o arquivo (pergunta, resposta curta, diagrama, explicação, comandos, armadilhas).
3. Adicione uma linha na tabela acima.

## Convenções

- **Um arquivo por dúvida**: nunca misture assuntos, para o link ficar estável e fácil de achar.
- **Numeração sequencial** com três dígitos. O número não muda mais, mesmo que o arquivo seja revisado.
- **Diagramas em Mermaid** (renderizam no GitHub e no VS Code com a extensão *Markdown Preview Mermaid Support*), mais uma versão ASCII quando ajudar a ler no terminal.
- **Estrutura fixa** de seções (veja o modelo), para você achar rápido o que procura.
- Se um tema crescer demais (ex.: muitas dúvidas sobre rede), crie subpastas por assunto (`rede/`, `armazenamento/`…) e mova os arquivos mantendo os números. Enquanto houver menos de ~30 arquivos, mantenha a pasta plana.
- Comandos curtos e reaproveitáveis vão também para [`../comandos.md`](../comandos.md).
