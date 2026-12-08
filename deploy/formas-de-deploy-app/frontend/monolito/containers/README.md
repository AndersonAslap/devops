# 🐳 Frontend em Containers (Docker)

> Empacotar o frontend em uma **imagem Docker** usando **build multi-stage**: o primeiro estágio usa **Node.js** para gerar o build; o segundo copia só o resultado para uma imagem **NGINX** mínima (SPA) ou **Node** enxuta (SSR). A imagem é publicada em um **registry** e executada com **Docker/Docker Compose** em qualquer host (VM, EC2, bare metal), normalmente atrás de um **proxy reverso** (Traefik, NGINX, Caddy) que faz TLS e roteamento. A mesma imagem roda no laptop, no CI, em homologação e em produção.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura do frontend em containers](arquitetura.svg)

---

## 1. Como funciona

### Build multi-stage

```mermaid
flowchart LR
    subgraph S1["Estágio 1: build (node:22-alpine ~ 180 MB)"]
        A[package*.json] --> B[npm ci]
        C[código-fonte] --> D[npm run build]
        B --> D --> E[dist/]
    end
    subgraph S2["Estágio 2: runtime (nginx:alpine ~ 25 MB)"]
        F[nginx.conf] --> G[imagem final]
        E -->|COPY --from=build| G
    end
    G --> R[(Registry<br/>ECR · GHCR · Harbor)]
```

| Vantagem do multi-stage | Explicação |
|---|---|
| Imagem pequena | Node, `node_modules` e código-fonte **não** vão para produção |
| Segura | Menos pacotes = menos vulnerabilidades |
| Reprodutível | O build acontece dentro de um ambiente fixo |
| Cache de camadas | `npm ci` só roda de novo se `package-lock.json` mudar |

---

## 2. Como fazer — passo a passo

### Passo 1 — Dockerfile para SPA (React/Vue/Angular com Vite)

```dockerfile
# syntax=docker/dockerfile:1
############ Estágio 1: build ############
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY . .
ARG VITE_APP_VERSION=dev
RUN npm run build

############ Estágio 2: runtime ############
FROM nginxinc/nginx-unprivileged:1.27-alpine
# roda como usuário não-root, ouvindo na porta 8080
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
# config em runtime: gerada a partir de variáveis de ambiente no start (ver entrypoint)
COPY --chmod=755 docker-entrypoint.d/40-config.sh /docker-entrypoint.d/40-config.sh
USER root
RUN chown 101:101 /usr/share/nginx/html     # permite ao entrypoint gravar config.json
USER 101
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD wget -qO- http://127.0.0.1:8080/healthz || exit 1
```

`nginx.conf` (dentro da imagem):

```nginx
server {
    listen 8080;
    root /usr/share/nginx/html;
    index index.html;
    gzip on;
    gzip_types text/css application/javascript application/json image/svg+xml;

    location = /healthz { access_log off; return 200 "ok"; }
    location ^~ /assets/ {
        add_header Cache-Control "public, max-age=31536000, immutable";
        try_files $uri =404;
    }
    location / {
        add_header Cache-Control "no-cache";
        try_files $uri $uri/ /index.html;
    }
}
```

### Passo 2 — Configuração em runtime (uma imagem para todos os ambientes)

`docker-entrypoint.d/40-config.sh`:

```sh
#!/bin/sh
# Gera /config.json a partir de variáveis de ambiente quando o container sobe
cat > /usr/share/nginx/html/config.json <<EOF
{ "apiUrl": "${API_URL:-/api}", "ambiente": "${AMBIENTE:-dev}" }
EOF
```

O app lê `/config.json` ao iniciar — **a mesma imagem** vai de homologação para produção (*build once, deploy many*).

### Passo 3 — `.dockerignore`

```
node_modules
dist
.git
*.log
.env*
coverage
```

### Passo 4 — Build e publicação

```bash
VERSION=1.4.2
docker build --build-arg VITE_APP_VERSION=$VERSION -t ghcr.io/empresa/frontend:$VERSION .
docker run --rm -p 8080:8080 -e API_URL=http://localhost:3000 ghcr.io/empresa/frontend:$VERSION  # teste local
docker push ghcr.io/empresa/frontend:$VERSION
```

Multi-arquitetura (Intel + ARM/Graviton):

```bash
docker buildx build --platform linux/amd64,linux/arm64 -t ghcr.io/empresa/frontend:$VERSION --push .
```

### Passo 5 — Executar no host com Docker Compose + Traefik

```yaml
# /opt/stack/docker-compose.yml
services:
  traefik:
    image: traefik:v3.1
    command:
      - --providers.docker=true
      - --providers.docker.exposedbydefault=false
      - --entrypoints.web.address=:80
      - --entrypoints.websecure.address=:443
      - --entrypoints.web.http.redirections.entrypoint.to=websecure
      - --certificatesresolvers.le.acme.tlschallenge=true
      - --certificatesresolvers.le.acme.email=ops@empresa.com
      - --certificatesresolvers.le.acme.storage=/letsencrypt/acme.json
    ports: ["80:80", "443:443"]
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - ./letsencrypt:/letsencrypt
    restart: unless-stopped

  frontend:
    image: ghcr.io/empresa/frontend:${FRONTEND_TAG}
    environment: { API_URL: /api, AMBIENTE: prod }
    deploy: { replicas: 2 }
    labels:
      - traefik.enable=true
      - traefik.http.routers.front.rule=Host(`app.empresa.com`)
      - traefik.http.routers.front.entrypoints=websecure
      - traefik.http.routers.front.tls.certresolver=le
      - traefik.http.services.front.loadbalancer.server.port=8080
      - traefik.http.services.front.loadbalancer.healthcheck.path=/healthz
    restart: unless-stopped

  api:
    image: ghcr.io/empresa/api:${API_TAG}
    labels:
      - traefik.enable=true
      - traefik.http.routers.api.rule=Host(`app.empresa.com`) && PathPrefix(`/api`)
      - traefik.http.routers.api.entrypoints=websecure
      - traefik.http.routers.api.tls.certresolver=le
      - traefik.http.services.api.loadbalancer.server.port=3000
    restart: unless-stopped
```

O Traefik descobre os containers pelas *labels*, emite certificados Let's Encrypt e balanceia entre as réplicas.

### Passo 6 — Deploy

```bash
# no host (ou via SSH a partir do CI)
cd /opt/stack
export FRONTEND_TAG=1.4.2
docker compose pull frontend
docker compose up -d --no-deps frontend     # recria só o frontend
docker image prune -f
```

```mermaid
sequenceDiagram
    participant CI as Pipeline
    participant REG as Registry
    participant H as Host Docker
    participant T as Traefik
    CI->>REG: push frontend:1.4.2
    CI->>H: ssh: FRONTEND_TAG=1.4.2 docker compose up -d frontend
    H->>REG: pull frontend:1.4.2
    H->>H: recria containers
    H-->>T: novos containers (labels)
    T->>H: health check /healthz → OK
    Note over T: tráfego vai para os novos containers
```

> Para **zero downtime** garantido com Compose, use duas definições (`frontend_blue`/`frontend_green`) e alterne qual tem `traefik.enable=true`, ou use a ferramenta `docker rollout`. Orquestradores (Swarm, Kubernetes, ECS) fazem rolling update nativamente.

### Passo 7 — Variante SSR (Next.js)

```dockerfile
FROM node:22-alpine AS deps
WORKDIR /app
COPY package*.json ./
RUN npm ci

FROM node:22-alpine AS build
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build                       # next.config: output: 'standalone'

FROM node:22-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production PORT=3000 HOSTNAME=0.0.0.0
RUN addgroup -S app && adduser -S app -G app
COPY --from=build --chown=app:app /app/.next/standalone ./
COPY --from=build --chown=app:app /app/.next/static ./.next/static
COPY --from=build --chown=app:app /app/public ./public
USER app
EXPOSE 3000
CMD ["node", "server.js"]
```

Imagem final ~150 MB (vs ~1 GB copiando `node_modules` inteiro).

---

## 3. Pipeline (GitHub Actions)

```yaml
jobs:
  build:
    runs-on: ubuntu-latest
    permissions: { contents: read, packages: write }
    steps:
      - uses: actions/checkout@v4
      - uses: docker/setup-buildx-action@v3
      - uses: docker/login-action@v3
        with: { registry: ghcr.io, username: ${{ github.actor }}, password: ${{ secrets.GITHUB_TOKEN }} }
      - uses: docker/build-push-action@v6
        with:
          push: true
          tags: ghcr.io/empresa/frontend:${{ github.sha }}
          cache-from: type=gha
          cache-to: type=gha,mode=max
  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment: production
    steps:
      - name: Deploy via SSH
        run: |
          ssh deploy@host.empresa.com "cd /opt/stack && FRONTEND_TAG=${{ github.sha }} docker compose up -d --no-deps frontend"
```

## 4. Checklist

- [ ] Multi-stage; imagem final só com NGINX/Node enxuto
- [ ] Usuário não-root no container
- [ ] Tag imutável (sha/semver), nunca só `latest` em produção
- [ ] Scan de vulnerabilidades (Trivy/ECR scan) no pipeline
- [ ] `HEALTHCHECK` e health check no proxy
- [ ] Configuração em runtime (`config.json`), não rebuild por ambiente
- [ ] Limpeza de imagens antigas no host
- [ ] Logs para stdout (coletados pelo Docker/agente)

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Imagem de 1 GB+ | Sem multi-stage / copiando `node_modules` | Multi-stage, `.dockerignore` |
| Build lento a cada mudança | `COPY . .` antes do `npm ci` | Copiar `package*.json` primeiro |
| Variável de ambiente "não funciona" na SPA | Variáveis são embutidas no build | `config.json` em runtime |
| `permission denied` no NGINX | Imagem unprivileged + porta 80 | Usar porta 8080 |
| Queda rápida no deploy | `compose up` recria sem rolling | Blue/green ou orquestrador |

---

⬅️ [Voltar ao Frontend](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
