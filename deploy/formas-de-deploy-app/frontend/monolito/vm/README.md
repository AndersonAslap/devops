# 🗄️ Frontend em Máquina Virtual

> Publicar o frontend em **uma (ou duas) VMs Linux** com **NGINX**, em qualquer lugar: data center próprio (VMware, Proxmox, Hyper-V) ou qualquer nuvem/VPS (Azure, GCP, DigitalOcean, Hetzner, Oracle, Lightsail). O pipeline gera o build, **copia para a VM via SSH (rsync)** em uma nova pasta de release e **troca um symlink** — deploy atômico e rollback instantâneo. Para SSR, a mesma VM roda o servidor Node.js atrás do NGINX.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura do frontend em VM](arquitetura.svg)

---

## 1. Como funciona

```mermaid
flowchart LR
    subgraph CI["Pipeline"]
        A[npm ci] --> B[npm run build] --> C[dist.tgz]
    end
    subgraph VM["VM web-01 (Ubuntu)"]
        R1["releases/2026-10-10_1530"]
        R2["releases/2026-10-14_0910"]
        CUR["current →"] --> R2
        NG[NGINX root /var/www/app/current]
    end
    C -->|rsync via SSH| R2
    NG --> CUR
    U((Usuários)) -->|HTTPS| NG
```

| Peça | Papel |
|---|---|
| **VM Linux** | Ubuntu/Debian/RHEL com NGINX |
| **DNS** | `app.empresa.com` → IP público da VM (ou do LB) |
| **Firewall** | 80/443 abertos; 22 só da rede do CI/bastion |
| **NGINX** | Serve `current/`, SPA fallback, cache, TLS, proxy `/api` |
| **Certbot** | Certificado Let's Encrypt com renovação automática |
| **Usuário `deploy`** | Conta restrita usada pelo pipeline (chave SSH, sem senha, sem sudo amplo) |

---

## 2. Como fazer — passo a passo

### Passo 1 — Preparar a VM (uma vez)

```bash
# como administrador
sudo apt update && sudo apt -y upgrade
sudo apt -y install nginx certbot python3-certbot-nginx rsync unattended-upgrades
sudo ufw allow OpenSSH && sudo ufw allow 'Nginx Full' && sudo ufw --force enable

# usuário de deploy
sudo adduser --disabled-password --gecos "" deploy
sudo mkdir -p /var/www/app/releases && sudo chown -R deploy:deploy /var/www/app
sudo -u deploy mkdir -p /home/deploy/.ssh
echo "ssh-ed25519 AAAA... ci@empresa" | sudo -u deploy tee /home/deploy/.ssh/authorized_keys
sudo chmod 600 /home/deploy/.ssh/authorized_keys

# endurecer o SSH
sudo sed -i 's/^#\?PasswordAuthentication .*/PasswordAuthentication no/' /etc/ssh/sshd_config
sudo sed -i 's/^#\?PermitRootLogin .*/PermitRootLogin no/' /etc/ssh/sshd_config
sudo systemctl reload ssh
```

> Automatize isso com **Ansible** (ou cloud-init) para conseguir recriar a VM do zero.

### Passo 2 — NGINX e TLS

Use o server block completo da página [Frontend servido pelo NGINX](../nginx/README.md#passo-2--server-block-para-spa-etcnginxsites-availableappempresacom) com `root /var/www/app/current;`.

```bash
sudo certbot --nginx -d app.empresa.com --redirect -m ops@empresa.com --agree-tos -n
sudo nginx -t && sudo systemctl reload nginx
```

### Passo 3 — Script de deploy no servidor (`/home/deploy/ativar-release.sh`)

```bash
#!/usr/bin/env bash
set -euo pipefail
RELEASE="$1"                                   # ex.: 2026-10-14_0910
BASE=/var/www/app
test -f "$BASE/releases/$RELEASE/index.html"   # sanidade: build completo?
ln -sfn "$BASE/releases/$RELEASE" "$BASE/current.tmp"
mv -Tf "$BASE/current.tmp" "$BASE/current"     # troca atômica
# mantém as 5 releases mais recentes
ls -1dt $BASE/releases/* | tail -n +6 | xargs -r rm -rf
echo "release ativa: $RELEASE"
```

### Passo 4 — Pipeline (GitHub Actions)

```yaml
name: deploy-vm
on: { push: { branches: [main] } }
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 22, cache: npm }
      - run: npm ci && npm run build
      - name: Configurar SSH
        run: |
          mkdir -p ~/.ssh
          echo "${{ secrets.DEPLOY_KEY }}" > ~/.ssh/id_ed25519 && chmod 600 ~/.ssh/id_ed25519
          echo "${{ secrets.KNOWN_HOSTS }}" > ~/.ssh/known_hosts   # fixa a identidade da VM
      - name: Enviar e ativar
        run: |
          REL=$(date +%F_%H%M%S)-${GITHUB_SHA::7}
          rsync -az --delete dist/ deploy@app.empresa.com:/var/www/app/releases/$REL/
          ssh deploy@app.empresa.com "/home/deploy/ativar-release.sh $REL"
      - name: Smoke test
        run: curl -fsS https://app.empresa.com/ | grep -q '<div id="root">'
```

### Passo 5 — Rollback

```bash
ssh deploy@app.empresa.com 'ls -1t /var/www/app/releases | sed -n 2p | xargs /home/deploy/ativar-release.sh'
```

### Passo 6 — Duas VMs (alta disponibilidade)

```mermaid
flowchart LR
    U((Usuários)) --> LB["LB do provedor<br/>ou HAProxy/NGINX + VIP"]
    LB --> V1[VM web-01<br/>NGINX]
    LB --> V2[VM web-02<br/>NGINX]
    CI[Pipeline] -->|rsync + ativar| V1
    CI -->|rsync + ativar| V2
```

- O pipeline envia para **todas** as VMs primeiro e **ativa** depois (ativação quase simultânea).
- Health check do LB em `/healthz`.
- Alternativa: **CDN na frente** (Cloudflare, CloudFront com origem customizada) para cache global e proteção.

### Variante SSR (Next.js na VM)

```ini
# /etc/systemd/system/next@.service  → next@3000, next@3001
[Service]
User=deploy
WorkingDirectory=/var/www/next/current
Environment=NODE_ENV=production PORT=%i
ExecStart=/usr/bin/node server.js       # build com output: 'standalone'
Restart=always
```

Deploy: enviar a release, trocar o symlink e reiniciar `next@3000` e `next@3001` **um de cada vez** (NGINX com `upstream` dos dois — ver [NGINX › SSR](../nginx/README.md#passo-3--variante-nginx-na-frente-de-um-servidor-ssr-nextjs)).

---

## 3. Checklist

- [ ] VM criada por automação (Ansible/cloud-init), não à mão
- [ ] SSH só com chave, sem root, porta 22 restrita
- [ ] Atualizações automáticas de segurança
- [ ] TLS com renovação testada (`certbot renew --dry-run`)
- [ ] Deploy por release + symlink atômico; rollback documentado
- [ ] `known_hosts` fixado no pipeline (evita MITM)
- [ ] Backup não é necessário para o build (ele é reproduzível) — mas sim da configuração (Git)
- [ ] Monitoração externa (uptime) + alerta de expiração do certificado

## 4. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| `Permission denied (publickey)` no pipeline | Chave errada / permissões do `.ssh` | `chmod 700 ~/.ssh`, `600 authorized_keys` |
| Site em branco após deploy | Build incompleto ativado | Verificação de `index.html` antes do symlink |
| Certificado expirou | Timer do certbot parado | `systemctl list-timers`, alerta de expiração |
| Disco cheio | Releases antigas acumuladas | Limpeza automática (mantém 5) |

---

⬅️ [Voltar ao Frontend](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
