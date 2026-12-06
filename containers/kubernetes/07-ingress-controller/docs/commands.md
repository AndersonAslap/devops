kind create cluster --name meucluster --config k8s/kind-config.yml

kind delete cluster meucluster

kubectl port-forward service/NOME_DO_SERVICE 8080:80