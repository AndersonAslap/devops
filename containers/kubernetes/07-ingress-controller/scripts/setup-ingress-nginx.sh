#!/usr/bin/env bash
#
# setup-ingress-nginx.sh
#
# Instala o ingress-nginx usando o manifesto "bare metal" oficial e fixa a
# NodePort HTTP do controller em 30000, que é a porta mapeada no kind:
#
#   k8s/kind-config.yml -> extraPortMappings: containerPort 30000 -> hostPort 80
#
# Fluxo de uma requisição depois do setup:
#   http://localhost:80 -> nó control-plane:30000 (NodePort) -> pod do ingress-nginx -> Service da app
#
# Uso:
#   ./scripts/setup-ingress-nginx.sh            # instala e fixa a porta 30000
#   ./scripts/setup-ingress-nginx.sh --test     # instala e sobe uma app de teste
#   HTTP_NODE_PORT=31000 ./scripts/setup-ingress-nginx.sh   # outra porta
#
set -euo pipefail

INGRESS_NGINX_VERSION="${INGRESS_NGINX_VERSION:-controller-v1.15.1}"
HTTP_NODE_PORT="${HTTP_NODE_PORT:-30000}"
HTTPS_NODE_PORT="${HTTPS_NODE_PORT:-30443}"
NAMESPACE="ingress-nginx"
SERVICE="ingress-nginx-controller"
MANIFEST_URL="https://raw.githubusercontent.com/kubernetes/ingress-nginx/${INGRESS_NGINX_VERSION}/deploy/static/provider/baremetal/deploy.yaml"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEST_MANIFEST="${SCRIPT_DIR}/../k8s/app-teste-ingress.yml"

RUN_TEST=false
[[ "${1:-}" == "--test" ]] && RUN_TEST=true

info() { echo -e "\033[1;34m[INFO]\033[0m $*"; }
ok()   { echo -e "\033[1;32m[OK]\033[0m   $*"; }
erro() { echo -e "\033[1;31m[ERRO]\033[0m $*" >&2; exit 1; }

# 1. Pré-requisitos ----------------------------------------------------------
info "Verificando pré-requisitos..."
command -v kubectl >/dev/null || erro "kubectl não encontrado no PATH."
command -v curl    >/dev/null || erro "curl não encontrado no PATH."
kubectl cluster-info >/dev/null 2>&1 || erro "Sem acesso ao cluster. Rode: kind create cluster --name meucluster --config k8s/kind-config.yml"
ok "Contexto atual: $(kubectl config current-context)"

# 2. A NodePort escolhida não pode estar em uso por outro Service ------------
# (o próprio ingress-nginx pode já estar com ela, numa reexecução do script)
DONO=$(kubectl get svc -A -o jsonpath="{range .items[*]}{.metadata.namespace}/{.metadata.name}{' '}{.spec.ports[*].nodePort}{'\n'}{end}" \
  | awk -v p="$HTTP_NODE_PORT" '{for (i=2; i<=NF; i++) if ($i == p) print $1}' \
  | grep -v "^${NAMESPACE}/${SERVICE}$" || true)
[[ -n "$DONO" ]] && erro "A NodePort ${HTTP_NODE_PORT} já está em uso por: ${DONO}"

# 3. Aplica o manifesto bare metal -------------------------------------------
info "Aplicando ingress-nginx ${INGRESS_NGINX_VERSION} (bare metal)..."
kubectl apply -f "$MANIFEST_URL"

# 4. O ajuste: fixar as NodePorts ---------------------------------------------
# O manifesto cria o Service como NodePort, mas sem "nodePort" definido, então
# o Kubernetes sorteia uma porta entre 30000-32767. Como o kind só encaminha a
# porta 30000 do nó para a porta 80 da máquina, a porta HTTP precisa ser 30000.
# O patch "merge" usa o campo "port" como chave para achar cada item da lista.
info "Fixando NodePort HTTP=${HTTP_NODE_PORT} e HTTPS=${HTTPS_NODE_PORT}..."
kubectl -n "$NAMESPACE" patch service "$SERVICE" --type=strategic -p "{
  \"spec\": {
    \"ports\": [
      { \"port\": 80,  \"nodePort\": ${HTTP_NODE_PORT} },
      { \"port\": 443, \"nodePort\": ${HTTPS_NODE_PORT} }
    ]
  }
}"

# 5. Espera o controller ficar pronto ------------------------------------------
info "Aguardando o pod do controller ficar Ready..."
kubectl -n "$NAMESPACE" rollout status deployment/"$SERVICE" --timeout=180s

# O job "admission-patch" grava o certificado (caBundle) no webhook de validação.
# Se um Ingress for criado antes disso, o apply falha com erro de x509.
# Não dá para esperar pelo job: ele se apaga sozinho ao terminar (ttlSecondsAfterFinished).
info "Aguardando o certificado do webhook de admissão..."
for _ in $(seq 1 60); do
  CA=$(kubectl get validatingwebhookconfiguration ingress-nginx-admission \
    -o jsonpath='{.webhooks[0].clientConfig.caBundle}' 2>/dev/null || true)
  [[ -n "$CA" ]] && break
  sleep 3
done
[[ -n "$CA" ]] || erro "O webhook de admissão não recebeu o caBundle. Veja: kubectl -n ${NAMESPACE} get jobs,pods"

PORTA_ATUAL=$(kubectl -n "$NAMESPACE" get svc "$SERVICE" -o jsonpath='{.spec.ports[?(@.name=="http")].nodePort}')
[[ "$PORTA_ATUAL" == "$HTTP_NODE_PORT" ]] || erro "NodePort HTTP ficou ${PORTA_ATUAL}, esperado ${HTTP_NODE_PORT}."

ok "ingress-nginx instalado."
kubectl -n "$NAMESPACE" get svc "$SERVICE"

# 6. Teste opcional ----------------------------------------------------------------
if $RUN_TEST; then
  info "Subindo a app de teste (${TEST_MANIFEST})..."
  kubectl apply -f "$TEST_MANIFEST"
  kubectl wait --for=condition=available deployment/app-teste --timeout=120s

  # O controller leva alguns segundos para carregar a regra do Ingress novo
  info "Testando http://localhost/ ..."
  for _ in $(seq 1 15); do
    if RESPOSTA=$(curl -sf http://localhost/); then
      ok "Resposta recebida pelo Ingress:"
      echo "$RESPOSTA" | head -5
      exit 0
    fi
    sleep 2
  done
  erro "Sem resposta em http://localhost/. Veja: kubectl -n ${NAMESPACE} logs deploy/${SERVICE}"
fi

echo
ok "Pronto. Crie um Ingress com ingressClassName: nginx e acesse via http://localhost"
