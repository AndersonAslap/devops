"""
svgkit — mini biblioteca para desenhar diagramas de arquitetura em SVG
com ícones no estilo "AWS Architecture Icons" (cores por categoria).

Não depende de nada além da biblioteca padrão do Python.
Cada diagrama é descrito por um dicionário (ver diagramas.py).

Coordenadas são em "células" de grade (col, row), aceitando frações.
"""
from __future__ import annotations

import html
import math

CELL_W = 170
CELL_H = 135
MARGIN_X = 40
TOP = 110          # espaço do título
ICON = 56          # tamanho do ícone

FONT = "Inter, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"

# --------------------------------------------------------------------------
# Paleta (cores oficiais das categorias de ícones AWS + algumas extras)
# --------------------------------------------------------------------------
C = {
    "compute": "#ED7100",
    "containers": "#ED7100",
    "network": "#8C4FFF",
    "storage": "#7AA116",
    "database": "#C925D1",
    "integration": "#E7157B",
    "mgmt": "#E7157B",
    "security": "#DD344C",
    "devtools": "#C925D1",
    "general": "#232F3E",
    "k8s": "#326CE5",
    "nginx": "#009639",
    "docker": "#1D63ED",
    "gray": "#5A6B86",
    "redis": "#D82C20",
    "postgres": "#336791",
    "kafka": "#231F20",
    "rabbit": "#FF6600",
    "github": "#24292F",
    "azure": "#0078D4",
    "gcp": "#4285F4",
}

# kind -> (cor, glifo, rótulo padrão)
KINDS = {
    "user": (C["gray"], "user", "Usuários"),
    "browser": (C["gray"], "browser", "Navegador"),
    "internet": (C["gray"], "globe", "Internet"),
    "dev": (C["gray"], "user", "Desenvolvedor"),
    "ec2": (C["compute"], "chip", "Amazon EC2"),
    "asg": (C["compute"], "asg", "Auto Scaling Group"),
    "vm": (C["gray"], "monitor", "Máquina Virtual"),
    "server": (C["gray"], "server", "Servidor"),
    "eks": (C["containers"], "k8s", "Amazon EKS"),
    "k8s": (C["k8s"], "k8s", "Kubernetes"),
    "pod": (C["k8s"], "cube", "Pod"),
    "ingress": (C["k8s"], "lb", "Ingress"),
    "ecs": (C["containers"], "containers", "Amazon ECS"),
    "fargate": (C["containers"], "fargate", "AWS Fargate"),
    "apprunner": (C["containers"], "rocket", "AWS App Runner"),
    "ecr": (C["containers"], "registry", "Amazon ECR"),
    "container": (C["docker"], "containers", "Container"),
    "docker": (C["docker"], "containers", "Docker"),
    "lambda": (C["compute"], "lambda", "AWS Lambda"),
    "apigw": (C["integration"], "api", "API Gateway"),
    "alb": (C["network"], "lb", "Application LB"),
    "nlb": (C["network"], "lb", "Network LB"),
    "lb": (C["network"], "lb", "Load Balancer"),
    "cloudfront": (C["network"], "globe", "CloudFront"),
    "route53": (C["network"], "dns", "Route 53"),
    "dns": (C["gray"], "dns", "DNS"),
    "cdn": (C["network"], "globe", "CDN"),
    "vpc": (C["network"], "cloudlock", "VPC"),
    "natgw": (C["network"], "nat", "NAT Gateway"),
    "cloudmap": (C["network"], "map", "Cloud Map"),
    "appmesh": (C["network"], "mesh", "Service Mesh"),
    "s3": (C["storage"], "bucket", "Amazon S3"),
    "efs": (C["storage"], "folder", "Amazon EFS"),
    "ebs": (C["storage"], "disk", "Amazon EBS"),
    "rds": (C["database"], "db", "Amazon RDS"),
    "aurora": (C["database"], "db", "Amazon Aurora"),
    "dynamodb": (C["database"], "dbbolt", "DynamoDB"),
    "elasticache": (C["database"], "bolt", "ElastiCache"),
    "db": (C["postgres"], "db", "PostgreSQL"),
    "redis": (C["redis"], "bolt", "Redis"),
    "sqs": (C["integration"], "queue", "Amazon SQS"),
    "sns": (C["integration"], "fan", "Amazon SNS"),
    "eventbridge": (C["integration"], "bolt", "EventBridge"),
    "stepfunctions": (C["integration"], "flow", "Step Functions"),
    "kafka": (C["kafka"], "fan", "Kafka / MSK"),
    "rabbitmq": (C["rabbit"], "queue", "RabbitMQ"),
    "cloudwatch": (C["mgmt"], "chart", "CloudWatch"),
    "xray": (C["mgmt"], "trace", "X-Ray"),
    "prometheus": ("#E6522C", "chart", "Prometheus"),
    "grafana": ("#F46800", "chart", "Grafana"),
    "ssm": (C["mgmt"], "terminal", "SSM"),
    "waf": (C["security"], "shield", "AWS WAF"),
    "acm": (C["security"], "lock", "ACM (TLS)"),
    "secrets": (C["security"], "key", "Secrets Manager"),
    "iam": (C["security"], "key", "IAM"),
    "cognito": (C["security"], "user", "Cognito"),
    "nginx": (C["nginx"], "N", "NGINX"),
    "certbot": (C["security"], "lock", "Let's Encrypt"),
    "github": (C["github"], "git", "GitHub Actions"),
    "cicd": (C["github"], "pipe", "CI/CD"),
    "codedeploy": (C["devtools"], "pipe", "CodeDeploy"),
    "terraform": ("#7B42BC", "tf", "Terraform"),
    "ansible": ("#EE0000", "A", "Ansible"),
    "argocd": ("#EF7B4D", "git", "Argo CD"),
    "worker": (C["compute"], "gear", "Worker"),
    "scheduler": (C["compute"], "clock", "Scheduler"),
    "service": (C["compute"], "cube", "Serviço"),
    "app": (C["compute"], "code", "Aplicação"),
    "static": (C["storage"], "files", "Arquivos estáticos"),
    "ssr": (C["compute"], "code", "Servidor SSR"),
    "hypervisor": (C["gray"], "layers", "Hypervisor"),
    "datacenter": (C["gray"], "building", "Data Center"),
    "firewall": (C["security"], "shield", "Firewall"),
    "consul": ("#E03875", "map", "Consul"),
    "keepalived": (C["gray"], "vip", "VIP / Keepalived"),
    "otel": ("#425CC7", "trace", "OpenTelemetry"),
    "edge": (C["network"], "lambda", "CloudFront Functions"),
    "oac": (C["security"], "lock", "OAC"),
}


def esc(t: str) -> str:
    return html.escape(str(t), quote=True)


# --------------------------------------------------------------------------
# Glifos (desenhados em uma caixa 0..64, traço branco)
# --------------------------------------------------------------------------
def glyph(name: str) -> str:
    s = 'stroke="#fff" stroke-width="2.6" fill="none" stroke-linecap="round" stroke-linejoin="round"'
    f = 'fill="#fff"'
    T = lambda txt, size=26, dy=0, w=800: (
        f'<text x="32" y="{41 + dy}" text-anchor="middle" font-family="{FONT}" '
        f'font-size="{size}" font-weight="{w}" fill="#fff">{esc(txt)}</text>'
    )
    g = {
        "user": f'<circle cx="32" cy="23" r="8" {s}/><path d="M16 48c2-10 8-14 16-14s14 4 16 14" {s}/>',
        "browser": f'<rect x="12" y="16" width="40" height="32" rx="4" {s}/><path d="M12 25h40" {s}/>'
                   f'<circle cx="17" cy="20.5" r="1.4" {f}/><circle cx="22" cy="20.5" r="1.4" {f}/>',
        "globe": f'<circle cx="32" cy="32" r="16" {s}/><ellipse cx="32" cy="32" rx="7" ry="16" {s}/>'
                 f'<path d="M16 32h32M18 24h28M18 40h28" {s}/>',
        "chip": f'<rect x="20" y="20" width="24" height="24" rx="3" {s}/><rect x="27" y="27" width="10" height="10" {f}/>'
                + "".join(f'<path d="M{x} 14v6M{x} 44v6M14 {x}h6M44 {x}h6" {s}/>' for x in (26, 32, 38)),
        "asg": f'<rect x="22" y="22" width="20" height="20" rx="2" {s}/><path d="M14 32h4M46 32h4M32 14v4M32 46v4" {s}/>'
               f'<path d="M12 28l-3 4 3 4M52 28l3 4-3 4M28 12l4-3 4 3M28 52l4 3 4-3" {s}/>',
        "monitor": f'<rect x="13" y="16" width="38" height="26" rx="3" {s}/><path d="M26 48h12M32 42v6" {s}/>',
        "server": "".join(f'<rect x="14" y="{y}" width="36" height="10" rx="2" {s}/><circle cx="20" cy="{y+5}" r="1.6" {f}/>'
                          for y in (14, 27, 40)),
        "k8s": f'<polygon points="32,12 47.6,19.5 51.5,36.4 40.7,50 23.3,50 12.5,36.4 16.4,19.5" {s}/>'
               f'<circle cx="32" cy="33" r="6" {s}/>'
               + "".join(f'<path d="M{32+6*math.cos(a):.1f} {33+6*math.sin(a):.1f}L{32+14*math.cos(a):.1f} {33+14*math.sin(a):.1f}" {s}/>'
                         for a in [(-math.pi/2 + i*2*math.pi/7) for i in range(7)]),
        "cube": f'<path d="M32 13l17 9v20l-17 9-17-9V22z" {s}/><path d="M15 22l17 9 17-9M32 31v20" {s}/>',
        "containers": f'<rect x="12" y="34" width="12" height="12" {s}/><rect x="26" y="34" width="12" height="12" {s}/>'
                      f'<rect x="40" y="34" width="12" height="12" {s}/><rect x="19" y="20" width="12" height="12" {s}/>'
                      f'<rect x="33" y="20" width="12" height="12" {s}/>',
        "fargate": f'<path d="M32 12l18 10v20L32 52 14 42V22z" {s}/><path d="M24 26h16M24 32h12M24 38h8" {s}/>',
        "rocket": f'<path d="M32 12c8 6 10 16 6 28h-12c-4-12-2-22 6-28z" {s}/><circle cx="32" cy="26" r="3" {s}/>'
                  f'<path d="M26 40l-6 8M38 40l6 8M32 42v8" {s}/>',
        "registry": f'<rect x="14" y="14" width="36" height="36" rx="3" {s}/><path d="M14 26h36M14 38h36M26 14v36" {s}/>',
        "lambda": T("λ", 34, 2, 700),
        "api": T("</>", 20, -2),
        "code": T("{ }", 22, -2),
        "lb": f'<circle cx="20" cy="32" r="6" {s}/><path d="M26 32h22M26 29l20-12M26 35l20 12" {s}/>'
              f'<path d="M44 14l3 3-3 3M45 29l3 3-3 3M44 44l3 3-3 3" {s}/>',
        "dns": T("53", 22, -2, 800),
        "cloudlock": f'<path d="M20 44a10 10 0 0 1 0-20 13 13 0 0 1 25 2 9 9 0 0 1-1 18z" {s}/><rect x="27" y="32" width="10" height="8" {f}/>',
        "nat": f'<circle cx="32" cy="32" r="16" {s}/>' + T("NAT", 13, -4, 800),
        "map": f'<path d="M14 18l12-4 12 4 12-4v32l-12 4-12-4-12 4z" {s}/><path d="M26 14v32M38 18v32" {s}/>',
        "mesh": "".join(f'<circle cx="{x}" cy="{y}" r="4" {s}/>' for x, y in ((18, 20), (46, 20), (32, 32), (18, 44), (46, 44)))
                + f'<path d="M21 23l8 7M43 23l-8 7M21 41l8-7M43 41l-8-7M22 20h20M22 44h20" {s}/>',
        "bucket": f'<ellipse cx="32" cy="20" rx="16" ry="5" {s}/><path d="M16 20l4 26c1 4 23 4 24 0l4-26" {s}/>',
        "folder": f'<path d="M12 20h14l4 5h22v21H12z" {s}/>',
        "disk": f'<rect x="14" y="18" width="36" height="28" rx="4" {s}/><circle cx="42" cy="32" r="3" {f}/>',
        "db": f'<ellipse cx="32" cy="18" rx="15" ry="5" {s}/><path d="M17 18v28c0 7 30 7 30 0V18" {s}/>'
              f'<path d="M17 27c0 7 30 7 30 0M17 36c0 7 30 7 30 0" {s}/>',
        "dbbolt": f'<ellipse cx="32" cy="18" rx="15" ry="5" {s}/><path d="M17 18v28c0 7 30 7 30 0V18" {s}/>'
                  f'<path d="M34 26l-6 10h8l-6 10" {s}/>',
        "bolt": f'<path d="M36 12L20 36h12l-4 16 16-24H32z" {s}/>',
        "queue": f'<rect x="10" y="24" width="44" height="16" rx="3" {s}/><path d="M21 24v16M32 24v16M43 24v16" {s}/>',
        "fan": f'<circle cx="18" cy="32" r="5" {s}/><circle cx="46" cy="18" r="4" {s}/><circle cx="46" cy="32" r="4" {s}/>'
               f'<circle cx="46" cy="46" r="4" {s}/><path d="M23 31l19-11M23 32h19M23 33l19 11" {s}/>',
        "flow": f'<rect x="24" y="10" width="16" height="10" rx="2" {s}/><rect x="12" y="40" width="16" height="10" rx="2" {s}/>'
                f'<rect x="36" y="40" width="16" height="10" rx="2" {s}/><path d="M32 20v8M20 40v-12h24v12" {s}/>',
        "chart": f'<path d="M14 48h36M16 42l9-10 8 6 13-16" {s}/><circle cx="46" cy="22" r="2.5" {f}/>',
        "trace": f'<path d="M12 20h20M20 30h22M28 40h24" {s}/><circle cx="12" cy="20" r="2" {f}/><circle cx="20" cy="30" r="2" {f}/>'
                 f'<circle cx="28" cy="40" r="2" {f}/>',
        "terminal": f'<rect x="12" y="16" width="40" height="32" rx="3" {s}/><path d="M19 26l7 6-7 6M30 39h12" {s}/>',
        "shield": f'<path d="M32 12l16 6v12c0 11-7 18-16 22-9-4-16-11-16-22V18z" {s}/><path d="M25 32l5 5 9-10" {s}/>',
        "lock": f'<rect x="18" y="28" width="28" height="22" rx="3" {s}/><path d="M24 28v-6a8 8 0 0 1 16 0v6" {s}/>'
                f'<circle cx="32" cy="39" r="2.5" {f}/>',
        "key": f'<circle cx="23" cy="32" r="8" {s}/><path d="M31 32h20M44 32v7M50 32v5" {s}/>',
        "N": T("N", 32, 2, 900),
        "A": T("A", 30, 1, 900),
        "tf": f'<path d="M18 14l12 7v13l-12-7zM32 22l12-7v13l-12 7zM32 37l12 7v-13M18 30l12 7v13l-12-7z" {s}/>',
        "git": f'<circle cx="22" cy="18" r="4" {s}/><circle cx="22" cy="46" r="4" {s}/><circle cx="42" cy="26" r="4" {s}/>'
               f'<path d="M22 22v20M42 30c0 8-20 6-20 12" {s}/>',
        "pipe": f'<path d="M10 32h10M26 32h12M44 32h10M50 28l4 4-4 4" {s}/><circle cx="23" cy="32" r="3" {s}/><circle cx="41" cy="32" r="3" {s}/>'
                f'<path d="M23 22v-4M41 42v4" {s}/>',
        "gear": f'<circle cx="32" cy="32" r="13" stroke="#fff" stroke-width="6" stroke-dasharray="5 4.2" fill="none"/>'
                f'<circle cx="32" cy="32" r="9" {s}/><circle cx="32" cy="32" r="3.5" {f}/>',
        "clock": f'<circle cx="32" cy="32" r="16" {s}/><path d="M32 22v10l7 5" {s}/>',
        "files": f'<path d="M20 14h16l8 8v28H20z" {s}/><path d="M36 14v8h8M25 32h14M25 39h14" {s}/>',
        "layers": f'<path d="M32 14l20 10-20 10-20-10z" {s}/><path d="M12 32l20 10 20-10M12 40l20 10 20-10" {s}/>',
        "building": f'<rect x="16" y="14" width="32" height="36" {s}/>'
                    + "".join(f'<rect x="{x}" y="{y}" width="5" height="5" {f}/>' for x in (21, 29.5, 38) for y in (20, 29))
                    + f'<rect x="28" y="40" width="8" height="10" {f}/>',
        "vip": f'<circle cx="32" cy="32" r="6" {f}/><circle cx="32" cy="32" r="12" {s}/><circle cx="32" cy="32" r="18" {s} opacity=".55"/>',
    }
    return g.get(name, T("?"))


# --------------------------------------------------------------------------
# Grupos (VPC, AZ, subnet, cluster ...)
# --------------------------------------------------------------------------
GROUPS = {
    # estilo: (borda, fundo, tracejado, cor do texto, glifo, cor do glifo)
    "cloud": ("#232F3E", "#FFFFFF", None, "#232F3E", "cloudlock", "#232F3E"),
    "region": ("#00A4A6", "none", "6 4", "#00A4A6", "globe", "#00A4A6"),
    "vpc": ("#8C4FFF", "none", None, "#8C4FFF", "cloudlock", "#8C4FFF"),
    "az": ("#147EBA", "none", "8 5", "#147EBA", None, None),
    "public": ("#7AA116", "#F2F6E8", None, "#248814", "lock", "#7AA116"),
    "private": ("#00A4A6", "#E6F6F7", None, "#147EBA", "lock", "#00A4A6"),
    "k8s": ("#326CE5", "#EEF3FD", "6 4", "#326CE5", "k8s", "#326CE5"),
    "namespace": ("#326CE5", "none", "3 3", "#326CE5", None, None),
    "cluster": ("#ED7100", "#FFF6EE", None, "#C25E00", "containers", "#ED7100"),
    "server": ("#5A6B86", "#F4F6FA", None, "#3D4A5F", "server", "#5A6B86"),
    "datacenter": ("#5A6B86", "#FAFAFB", "6 4", "#3D4A5F", "building", "#5A6B86"),
    "generic": ("#7D8998", "none", "6 4", "#5A6B86", None, None),
    "edge": ("#8C4FFF", "#F6F1FF", "6 4", "#6B2FE0", "globe", "#8C4FFF"),
    "service": ("#ED7100", "none", "4 3", "#C25E00", None, None),
    "pipeline": ("#24292F", "#F6F8FA", None, "#24292F", "git", "#24292F"),
    "obs": ("#E7157B", "#FDF0F6", "6 4", "#B0105C", "chart", "#E7157B"),
}


class Diagram:
    def __init__(self, spec: dict):
        self.spec = spec
        self.nodes = {}
        self.parts_groups = []
        self.parts_edges = []
        self.parts_nodes = []
        self.max_x = 0
        self.max_y = 0
        self.colors = set()

    # -- coordenadas -------------------------------------------------------
    @staticmethod
    def gx(col):
        return MARGIN_X + col * CELL_W

    @staticmethod
    def gy(row):
        return TOP + row * CELL_H

    def center(self, col, row):
        return self.gx(col) + CELL_W / 2, self.gy(row) + CELL_H / 2 - 12

    # -- grupos ------------------------------------------------------------
    def group(self, g):
        style = GROUPS[g.get("style", "generic")]
        border, fill, dash, tcolor, gl, gcolor = style
        c0, r0, c1, r1 = g["box"]
        x, y = self.gx(c0), self.gy(r0)
        w, h = self.gx(c1) - x, self.gy(r1) - y
        self.max_x = max(self.max_x, x + w)
        self.max_y = max(self.max_y, y + h)
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        out = [f'<g class="group">',
               f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" '
               f'stroke="{border}" stroke-width="1.6"{dash_attr}/>']
        tx = x + 12
        if gl:
            out.append(f'<rect x="{x}" y="{y}" width="30" height="30" rx="8" fill="{gcolor}"/>')
            out.append(f'<g transform="translate({x+1},{y+1}) scale(0.4375)">{glyph(gl)}</g>')
            tx = x + 40
        out.append(f'<text x="{tx}" y="{y+20}" font-family="{FONT}" font-size="13" font-weight="700" '
                   f'fill="{tcolor}">{esc(g["label"])}</text>')
        out.append("</g>")
        self.parts_groups.append("\n".join(out))

    # -- nós ---------------------------------------------------------------
    def node(self, n):
        kind = n.get("kind", "app")
        color, gl, default_label = KINDS[kind]
        color = n.get("color", color)
        label = n.get("label", default_label)
        sub = n.get("sub")
        cx, cy = self.center(*n["at"])
        x, y = cx - ICON / 2, cy - ICON / 2
        lines = label.split("\n")
        nlines = len(lines) + (1 if sub else 0)
        self.nodes[n["id"]] = {"cx": cx, "cy": cy, "bottom": cy + ICON / 2 + 6 + 15 * nlines, "top": cy - ICON / 2 - 4}
        self.max_x = max(self.max_x, cx + CELL_W / 2)
        self.max_y = max(self.max_y, cy + ICON / 2 + 18 * nlines + 10)
        stack = n.get("stack", 1)
        out = ['<g class="node">']
        for i in range(stack - 1, 0, -1):
            out.append(f'<rect x="{x + 5*i}" y="{y - 5*i}" width="{ICON}" height="{ICON}" rx="10" fill="{color}" '
                       f'opacity="{0.35 + 0.2*(stack - i)/stack:.2f}"/>')
        out.append(f'<rect x="{x}" y="{y}" width="{ICON}" height="{ICON}" rx="10" fill="{color}" filter="url(#sh)"/>')
        out.append(f'<g transform="translate({x},{y}) scale(0.875)">{glyph(gl)}</g>')
        ty = y + ICON + 17
        for ln in lines:
            out.append(f'<text x="{cx}" y="{ty}" text-anchor="middle" font-family="{FONT}" font-size="12.5" '
                       f'font-weight="650" fill="#1B2533">{esc(ln)}</text>')
            ty += 15
        if sub:
            out.append(f'<text x="{cx}" y="{ty}" text-anchor="middle" font-family="{FONT}" font-size="11" '
                       f'fill="#5A6B86">{esc(sub)}</text>')
        if n.get("badge"):
            out.append(f'<rect x="{x + ICON - 14}" y="{y - 10}" width="{8 + 7*len(n["badge"])}" height="18" rx="9" '
                       f'fill="#1B2533"/><text x="{x + ICON - 10}" y="{y + 3}" font-family="{FONT}" font-size="11" '
                       f'font-weight="700" fill="#fff">{esc(n["badge"])}</text>')
        out.append("</g>")
        self.parts_nodes.append("\n".join(out))

    # -- arestas -----------------------------------------------------------
    def edge(self, e):
        a, b = self.nodes[e["from"]], self.nodes[e["to"]]
        color = e.get("color", "#3D4A5F")
        dash = ' stroke-dasharray="6 5"' if e.get("dashed") else ""
        pad = ICON / 2 + 8
        ax, ay, bx, by = a["cx"], a["cy"], b["cx"], b["cy"]
        route = e.get("route", "auto")
        pts = []
        if e.get("via"):
            mids = [self.center(*v) for v in e["via"]]
            pts = [self._trim(a, mids[0], True)] + mids + [self._trim(b, mids[-1], False)]
        elif abs(ay - by) < 4 or route == "h":
            sgn = 1 if bx > ax else -1
            pts = [(ax + sgn * pad, ay), (bx - sgn * pad, ay)]
        elif abs(ax - bx) < 4 or route == "v":
            if by > ay:
                pts = [(ax, a["bottom"] + 2), (ax, b["top"] - 6)]
            else:
                pts = [(ax, a["top"] - 4), (ax, b["bottom"] + 4)]
        elif route == "vh":
            if by > ay:
                start = (ax, a["bottom"] + 2)
            else:
                start = (ax, a["top"] - 4)
            sgn = 1 if bx > ax else -1
            pts = [start, (ax, by), (bx - sgn * pad, by)]
        else:  # hv (padrão)
            sgn = 1 if bx > ax else -1
            end = (bx, b["top"] - 6) if by > ay else (bx, b["bottom"] + 4)
            pts = [(ax + sgn * pad, ay), (bx, ay), end]
        d = "M" + " L".join(f"{px:.1f} {py:.1f}" for px, py in pts)
        mid = color.lstrip("#")
        self.colors.add(color)
        marker_end = f' marker-end="url(#a{mid})"' if not e.get("noarrow") else ""
        marker_start = f' marker-start="url(#s{mid})"' if e.get("both") else ""
        out = [f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2"{dash}{marker_end}{marker_start}/>']
        # rótulo no meio do maior segmento
        if e.get("label") or e.get("step"):
            segs = list(zip(pts, pts[1:]))
            if "lseg" in e:
                (x1, y1), (x2, y2) = segs[e["lseg"]]
            else:
                (x1, y1), (x2, y2) = max(segs, key=lambda s: math.dist(*s))
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            if e.get("label"):
                lab = e["label"]
                w = 7 * len(lab) + 14
                out.append(f'<rect x="{mx - w/2}" y="{my - 10}" width="{w}" height="20" rx="10" fill="#fff" '
                           f'stroke="{color}" stroke-width="1"/>')
                out.append(f'<text x="{mx}" y="{my + 4}" text-anchor="middle" font-family="{FONT}" font-size="11" '
                           f'font-weight="600" fill="{color}">{esc(lab)}</text>')
                if e.get("step"):
                    mx -= w / 2 + 12
            if e.get("step"):
                out.append(f'<circle cx="{mx}" cy="{my}" r="11" fill="#FF9900" stroke="#fff" stroke-width="2"/>')
                out.append(f'<text x="{mx}" y="{my + 4}" text-anchor="middle" font-family="{FONT}" font-size="12" '
                           f'font-weight="800" fill="#1B2533">{e["step"]}</text>')
        self.parts_edges.append("\n".join(out))

    def _trim(self, n, toward, is_start):
        """Ponto na borda do nó n, na direção (ortogonal) do ponto toward."""
        cx, cy = n["cx"], n["cy"]
        tx, ty = toward
        pad = ICON / 2 + 8
        if abs(tx - cx) >= abs(ty - cy):
            return (cx + (pad if tx > cx else -pad), cy)
        if ty > cy:
            return (cx, n["bottom"] + (2 if is_start else 4))
        return (cx, n["top"] - (4 if is_start else 6))

    # -- render ------------------------------------------------------------
    def render(self) -> str:
        sp = self.spec
        for g in sp.get("groups", []):
            self.group(g)
        for n in sp["nodes"]:
            self.node(n)
        for e in sp.get("edges", []):
            self.edge(e)

        width = max(self.max_x + MARGIN_X, 900)
        steps = [e for e in sp.get("edges", []) if e.get("step") and e.get("desc")]
        steps = sorted({e["step"]: e for e in steps}.values(), key=lambda e: e["step"])
        notes = sp.get("notes", [])
        legend_y = self.max_y + 30
        cols = 2 if width > 1000 else 1
        rows = math.ceil(len(steps) / cols) if steps else 0
        legend_h = (40 + rows * 24) if steps else 0
        notes_h = (30 + len(notes) * 20) if notes else 0
        height = legend_y + legend_h + notes_h + 40

        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
               f'viewBox="0 0 {width:.0f} {height:.0f}" role="img" aria-label="{esc(sp["title"])}">',
               "<defs>",
               '<filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="2" '
               'stdDeviation="2" flood-color="#1B2533" flood-opacity=".22"/></filter>',
               *[f'<marker id="a{c.lstrip("#")}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
                 f'orient="auto"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>'
                 f'<marker id="s{c.lstrip("#")}" viewBox="0 0 10 10" refX="2" refY="5" markerWidth="7" markerHeight="7" '
                 f'orient="auto"><path d="M10 0L0 5L10 10z" fill="{c}"/></marker>' for c in sorted(self.colors)],
               '<linearGradient id="hdr" x1="0" x2="1"><stop offset="0" stop-color="#232F3E"/>'
               '<stop offset="1" stop-color="#3B4A63"/></linearGradient>',
               "</defs>",
               f'<rect x="0" y="0" width="{width:.0f}" height="{height:.0f}" rx="16" fill="#FBFCFE" stroke="#D5DBE5"/>',
               f'<rect x="0" y="0" width="{width:.0f}" height="78" rx="16" fill="url(#hdr)"/>',
               f'<rect x="0" y="60" width="{width:.0f}" height="18" fill="#3B4A63" opacity="0"/>',
               f'<rect x="0" y="74" width="{width:.0f}" height="4" fill="#FF9900"/>',
               f'<text x="{MARGIN_X}" y="36" font-family="{FONT}" font-size="22" font-weight="800" fill="#fff">'
               f'{esc(sp["title"])}</text>',
               f'<text x="{MARGIN_X}" y="60" font-family="{FONT}" font-size="13.5" fill="#C9D3E3">'
               f'{esc(sp.get("subtitle", ""))}</text>']
        if sp.get("tag"):
            tw = 9.4 * len(sp["tag"]) + 28
            out.append(f'<rect x="{width - MARGIN_X - tw}" y="22" width="{tw}" height="30" rx="15" fill="#FF9900"/>'
                       f'<text x="{width - MARGIN_X - tw/2}" y="42" text-anchor="middle" font-family="{FONT}" '
                       f'font-size="13" font-weight="800" fill="#1B2533">{esc(sp["tag"])}</text>')
        out += self.parts_groups + self.parts_edges + self.parts_nodes

        if steps:
            out.append(f'<text x="{MARGIN_X}" y="{legend_y + 4}" font-family="{FONT}" font-size="14" font-weight="800" '
                       f'fill="#1B2533">Fluxo</text>')
            colw = (width - 2 * MARGIN_X) / cols
            for i, e in enumerate(steps):
                c, r = (i // rows, i % rows) if cols == 2 else (0, i)
                x = MARGIN_X + c * colw
                y = legend_y + 30 + r * 24
                out.append(f'<circle cx="{x + 10}" cy="{y - 4}" r="10" fill="#FF9900"/>'
                           f'<text x="{x + 10}" y="{y}" text-anchor="middle" font-family="{FONT}" font-size="11.5" '
                           f'font-weight="800" fill="#1B2533">{e["step"]}</text>'
                           f'<text x="{x + 28}" y="{y}" font-family="{FONT}" font-size="12.5" fill="#33404F">'
                           f'{esc(e["desc"])}</text>')
        if notes:
            ny = legend_y + legend_h + 10
            for i, nt in enumerate(notes):
                out.append(f'<text x="{MARGIN_X}" y="{ny + i*20}" font-family="{FONT}" font-size="12" '
                           f'fill="#5A6B86">• {esc(nt)}</text>')
        out.append("</svg>")
        return "\n".join(out)


def render(spec: dict) -> str:
    return Diagram(spec).render()
