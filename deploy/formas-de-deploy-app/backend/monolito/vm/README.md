# 🗄️ Monolito em Máquinas Virtuais (VM)

> Rodar o monolito em **VMs Linux** que você administra — em um **data center próprio** (VMware vSphere, Proxmox, Hyper-V, OpenStack) ou em **qualquer nuvem IaaS** (Azure VM, Google Compute Engine, OCI, DigitalOcean, Hetzner). Diferente do [EC2](../ec2/README.md), aqui **não assumimos serviços gerenciados** da AWS: balanceador, banco, backup e monitoração são peças que você monta.

📄 **Quando usar / não usar e trade-offs:** [QUANDO-USAR.md](QUANDO-USAR.md)

![Arquitetura do monolito em VMs](arquitetura.svg)

---

## 1. Como funciona

### As camadas de uma VM

```mermaid
flowchart TB
    subgraph HW["🖥️ Servidor físico (host)"]
        HV["Hypervisor (ESXi, KVM/Proxmox, Hyper-V)"]
        subgraph VM1["VM app-01"]
            OS1["Linux (Ubuntu/RHEL)"] --> RT1["Runtime (JVM, Node, Python)"] --> APP1["Monolito (systemd)"]
        end
        subgraph VM2["VM db-01"]
            OS2["Linux"] --> PG["PostgreSQL"]
        end
        HV --> VM1
        HV --> VM2
    end
```

Uma VM é um computador "virtual" com CPU, memória e disco **reservados**. Você é dono de **tudo dentro dela**: sistema operacional, pacotes, usuários, firewall, logs, backups.

### Peças da solução

| Peça | Tecnologia comum | Papel |
|---|---|---|
| **DNS** | Bind, Cloudflare, Route 53, Azure DNS | Nome → IP público (VIP) |
| **Firewall de borda** | pfSense, FortiGate, NSG (Azure), firewall rules (GCP) | Libera só 80/443 para o balanceador |
| **Balanceador** | **HAProxy** ou **NGINX** em 2 VMs + **Keepalived** (VIP com VRRP) | Distribui requisições e faz health check |
| **VMs de aplicação** | 2+ VMs idênticas, app como serviço `systemd` | Executam o monolito |
| **Banco** | PostgreSQL/MySQL com réplica (streaming replication, Patroni) | Persistência com alta disponibilidade |
| **Automação** | **Ansible** (configuração + deploy), Terraform (criar VMs) | Garante que todas as VMs fiquem iguais |
| **Observabilidade** | Prometheus + node_exporter + Grafana, Loki/ELK | Métricas, logs e alertas |
| **Backup** | pgBackRest/Barman + snapshots de VM | Recuperação de desastre |

### Alta disponibilidade do balanceador (VIP)

```mermaid
sequenceDiagram
    participant C as Cliente
    participant V as VIP 203.0.113.10
    participant L1 as lb-01 (MASTER)
    participant L2 as lb-02 (BACKUP)
    C->>V: HTTPS
    V->>L1: lb-01 detém o VIP
    Note over L1,L2: Keepalived troca anúncios VRRP a cada 1s
    L1--xL1: lb-01 cai
    L2->>L2: não recebe VRRP → assume o VIP (≈2-3s)
    C->>V: HTTPS (nova conexão)
    V->>L2: lb-02 atende
```

> Em nuvens IaaS (Azure, GCP, OCI) normalmente você **troca o par HAProxy+Keepalived pelo load balancer gerenciado** do provedor — o restante deste documento continua valendo.

---

## 2. Como fazer — passo a passo

### Passo 1 — Provisionar as VMs (Terraform)

Exemplo com Proxmox (a ideia é a mesma para vSphere, Azure, GCP):

```hcl
resource "proxmox_vm_qemu" "app" {
  count       = 2
  name        = "app-0${count.index + 1}"
  target_node = "pve-0${count.index + 1}"    # VMs em hosts físicos diferentes!
  clone       = "ubuntu-24.04-template"
  cores       = 2
  memory      = 4096
  ipconfig0   = "ip=10.20.0.1${count.index + 1}/24,gw=10.20.0.1"
  sshkeys     = file("~/.ssh/deploy.pub")
}
```

> ⚠️ **Antiafinidade:** coloque as réplicas em **hosts físicos diferentes**; duas VMs no mesmo host caem juntas.

### Passo 2 — Configuração base com Ansible

Inventário (`inventory/prod.ini`):

```ini
[lb]
lb-01 ansible_host=10.20.0.5
lb-02 ansible_host=10.20.0.6

[app]
app-01 ansible_host=10.20.0.11
app-02 ansible_host=10.20.0.12

[db]
db-01 ansible_host=10.20.1.11
db-02 ansible_host=10.20.1.12
```

Playbook de *hardening* e runtime (`base.yml`, trecho):

```yaml
- hosts: app
  become: true
  tasks:
    - name: Atualizações de segurança automáticas
      apt: { name: unattended-upgrades, state: present }
    - name: Runtime da aplicação
      apt: { name: openjdk-21-jre-headless, state: present, update_cache: true }
    - name: Usuário de serviço
      user: { name: app, system: true, home: /opt/app, shell: /usr/sbin/nologin }
    - name: Firewall - só o balanceador acessa a porta 8080
      ufw: { rule: allow, port: "8080", src: "{{ item }}" }
      loop: ["10.20.0.5", "10.20.0.6"]
    - name: SSH somente pela rede de gestão
      ufw: { rule: allow, port: "22", src: "10.99.0.0/24" }
    - name: Ativar firewall
      ufw: { state: enabled, policy: deny }
    - name: Unit do systemd
      template: { src: app.service.j2, dest: /etc/systemd/system/app.service }
      notify: reload systemd
  handlers:
    - name: reload systemd
      systemd: { daemon_reload: true }
```

### Passo 3 — Balanceador (HAProxy + Keepalived)

`/etc/haproxy/haproxy.cfg`:

```haproxy
global
    maxconn 20000
defaults
    mode http
    timeout connect 5s
    timeout client  60s
    timeout server  60s
    option httplog

frontend https_in
    bind :80
    bind :443 ssl crt /etc/haproxy/certs/api.pem alpn h2,http/1.1
    http-request redirect scheme https unless { ssl_fc }
    default_backend app

backend app
    balance leastconn
    option httpchk GET /health
    http-check expect status 200
    default-server inter 3s fall 3 rise 2
    server app-01 10.20.0.11:8080 check
    server app-02 10.20.0.12:8080 check
```

`/etc/keepalived/keepalived.conf` (em `lb-01`; em `lb-02` use `state BACKUP` e `priority 100`):

```conf
vrrp_script chk_haproxy {
    script "/usr/bin/pidof haproxy"
    interval 2
}
vrrp_instance VI_1 {
    state MASTER
    interface eth0
    virtual_router_id 51
    priority 110
    advert_int 1
    virtual_ipaddress { 10.20.0.10/24 }
    track_script { chk_haproxy }
}
```

### Passo 4 — Banco com réplica

- **Simples:** PostgreSQL primário + réplica por *streaming replication*; failover **manual** documentado.
- **Robusto:** **Patroni** + etcd (3 nós) para failover **automático**, com HAProxy apontando sempre para o primário.
- **Backup:** pgBackRest com backup completo semanal + incremental diário + WAL contínuo para outro site/objeto (S3, MinIO). **Teste a restauração mensalmente.**

### Passo 5 — Deploy da aplicação (rolling com Ansible)

```yaml
# deploy.yml
- hosts: app
  become: true
  serial: 1                 # uma VM por vez = rolling update
  max_fail_percentage: 0    # se uma falhar, para tudo
  vars:
    version: "{{ lookup('env', 'APP_VERSION') }}"
  pre_tasks:
    - name: Tirar a VM do balanceador
      community.general.haproxy:
        state: disabled
        host: "{{ inventory_hostname }}"
        backend: app
        socket: /run/haproxy/admin.sock
        drain: true
      delegate_to: "{{ item }}"
      loop: "{{ groups['lb'] }}"
  tasks:
    - name: Baixar artefato
      get_url:
        url: "https://artefatos.interno/app/app-{{ version }}.jar"
        dest: "/opt/app/releases/app-{{ version }}.jar"
    - name: Apontar symlink "current"
      file:
        src: "/opt/app/releases/app-{{ version }}.jar"
        dest: /opt/app/app.jar
        state: link
    - name: Reiniciar serviço
      systemd: { name: app, state: restarted }
    - name: Esperar ficar saudável
      uri: { url: "http://localhost:8080/health", status_code: 200 }
      register: h
      retries: 30
      delay: 2
      until: h.status == 200
  post_tasks:
    - name: Devolver a VM ao balanceador
      community.general.haproxy:
        state: enabled
        host: "{{ inventory_hostname }}"
        backend: app
        socket: /run/haproxy/admin.sock
      delegate_to: "{{ item }}"
      loop: "{{ groups['lb'] }}"
```

Pipeline (Jenkins, GitLab CI ou GitHub Actions com *runner* dentro da rede):

```mermaid
flowchart LR
    A[git push] --> B[Build + testes]
    B --> C[Publica artefato<br/>Nexus/Artifactory]
    C --> D[Migração do banco]
    D --> E[ansible-playbook deploy.yml<br/>serial: 1]
    E --> F{Smoke test}
    F -->|ok| G[✅ Fim]
    F -->|falha| H[Rollback: symlink<br/>para versão anterior]
```

> 💡 A estrutura `releases/` + symlink `current` torna o **rollback instantâneo**: basta reapontar o link e reiniciar.

### Passo 6 — Observabilidade

```mermaid
flowchart LR
    subgraph VMs
        NE[node_exporter] 
        APPM[/metrics da app/]
        PT[promtail]
    end
    NE --> P[Prometheus]
    APPM --> P
    PT --> L[Loki]
    P --> G[Grafana]
    L --> G
    P --> AM[Alertmanager] --> CH[Slack / e-mail / PagerDuty]
```

Alertas essenciais: VM fora do ar, disco > 80%, memória > 90%, 5xx no HAProxy, réplica do banco atrasada (`replication lag`), certificado TLS vencendo em < 15 dias, backup não executado.

---

## 3. Estratégias de atualização

| Estratégia | Como | Observação |
|---|---|---|
| **Rolling** (padrão) | `serial: 1` no Ansible + drenagem no HAProxy | Zero downtime com 2+ VMs |
| **Blue/Green** | Dois pools (`app_blue`, `app_green`) no HAProxy; troca o `default_backend` | Requer o dobro de VMs |
| **Canary** | `weight` diferente por servidor no HAProxy (ex.: 10 vs 90) | Exige métricas por versão |
| **Imutável** | Nova VM a partir de template (Packer) e descarta a antiga | Elimina *configuration drift* |

## 4. Checklist de produção

- [ ] 2+ VMs de app em **hosts físicos diferentes** (antiafinidade)
- [ ] Balanceador redundante (VIP com Keepalived ou LB gerenciado)
- [ ] TLS com renovação automática (certbot/ACME ou PKI interna)
- [ ] Firewall: app só aceita tráfego do LB; banco só aceita das VMs de app
- [ ] SSH apenas via bastion/VPN, com chave; sem senha; sem root
- [ ] Atualizações de segurança automáticas e janela de manutenção
- [ ] Backup do banco testado (restore real!) e cópia fora do site
- [ ] Monitoração + alertas + logs centralizados
- [ ] Toda configuração em Ansible/Terraform no Git (nada feito à mão)
- [ ] Plano de capacidade: o que acontece se 1 host físico cair?

## 5. Problemas comuns

| Sintoma | Causa provável | Correção |
|---|---|---|
| Duas VMs com comportamentos diferentes | Alteração manual (*drift*) | Tudo via Ansible; recriar VM a partir do template |
| Ambos os LBs com o VIP (*split brain*) | Multicast VRRP bloqueado | Use `unicast_peer` no Keepalived |
| Disco cheio derruba a app | Logs sem rotação | `logrotate`, `journald` com `SystemMaxUse` |
| Failover do banco perde dados | Réplica assíncrona atrasada | Monitorar lag; replicação síncrona para dados críticos |
| Deploy "funciona na minha máquina" | Versões de runtime diferentes | Fixar versões no Ansible; considerar containers |

---

⬅️ [Voltar ao Monolito](../README.md) · ⚖️ [Quando usar](QUANDO-USAR.md)
