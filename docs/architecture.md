# Architecture (current — 2026-12-30)

> Older diagrams in `pi/docs/` describe earlier iterations (Traefik, Netdata, Windows Docker stack). This document is the current source of truth for AutoBot.

## Topology

```mermaid
graph TB
    subgraph Devices["Owner devices (Tailscale tailnet)"]
        LAP[Laptop]
        PHONE[Phone]
        MAC[Mac]
    end

    subgraph Tailnet["Tailscale Serve — 12 tailnet-only HTTPS routes"]
        ROOT["autobot-1.taila24d04.ts.net/ → Homepage"]
        P["8443 Gitea · 8444 Kuma · 8445 Beszel"]
        W["8446 Portfolio · 8447 Writing · 8450 FileBrowser"]
        S["8448 Pi-hole · 8449 Headscale · 8452 Vaultwarden · 8453 Syncthing · 8451 ttyd"]
    end

    subgraph Pi["AutoBot — Raspberry Pi 4B 4GB, 2TB SSD, Debian aarch64"]
        subgraph Docker["Docker Engine (17 containers)"]
            CADDY["portal-caddy :8082/:8087/:8090/:8091"]
            HOMEPAGE["portal-homepage :3000"]
            FB["portal-filebrowser :9080"]
            SOCK["portal-socket-proxy :2375"]
            PIHOLE["pihole + unbound (DNS)"]
            GITEA["gitea :8087"]
            VW["vaultwarden :8081"]
            BESZEL["beszel + beszel-agent"]
            KUMA["uptime-kuma :8082"]
            SAMBA["samba :445 (LAN)"]
            SYNC["syncthing :22000"]
            HS["headscale :8086 (legacy)"]
            HG["honeygain"]
            PORT["portfolio :8090"]
            WRITE["vansh-portfolio :8091"]
        end
        TB["TinyBot v2.3 (systemd, Telegram polling)"]
        BKP["restic local repo (/mnt/nas/backup/restic-repo) + capped B2 off-site"]
    end

    LAP -->|WireGuard| ROOT
    PHONE -->|WireGuard| ROOT
    MAC -->|WireGuard| ROOT
    ROOT --> HOMEPAGE
    P --> CADDY
    W --> CADDY
    S --> PIHOLE
    S --> VW
    S --> SYNC
    S --> HS
    HOMEPAGE --> SOCK
    CADDY --> GITEA
    CADDY --> KUMA
    CADDY --> BESZEL
    CADDY --> PORT
    CADDY --> WRITE
    TB -->|owner chat only| TelegramAPI[Telegram Bot API]
    BKP -->|nightly| NAS["/mnt/nas"]
    BKP -->|04:15 capped| B2[Backblaze B2]
```

## Access boundaries

- **Tailscale only:** all web dashboards (12 HTTPS routes on `autobot-1.taila24d04.ts.net`, `tailnet only`).
- **LAN `192.168.68.63`:** SSH (key-only) and Samba SMB shares only — **no dashboards on the LAN**.
- **No service depends on the Tailscale IP at container start.** Web apps bind `127.0.0.1` or run only on the internal `proxy` network (reached via `portal-caddy`); peer-facing ports use `0.0.0.0` (Samba `445`, Syncthing `22000/tcp`, Headscale `3478/udp` + `8086`). This removes the `cannot assign requested address` startup failure seen on 2026-12-29.

## Storage layout

| Path | Size (Dec 2026) | Contents |
|---|---|---|
| `/mnt/nas/backup/restic-repo` | 49 GiB | Local restic repo (293 snapshots, verified) |
| `/mnt/nas/02. shared/04. Mac_Backups/Videos` | 48 GiB | Mac videos (excluded from off-site by design) |
| `/var/lib/docker` | 2.3 GiB | Images + 18 volumes (Uptime Kuma 222 MiB largest) |
| `/mnt/nas/01. sync/private-sync` | 32 MiB | Syncthing private sync |
| `/mnt/nas/02. shared/01. PI Files/01. pi-utility-server` | 56 MiB | This repo + local backup scratch |

## Retired / superseded

- Windows-hosted observability/secrets/auth stack (Grafana, Prometheus, Loki, Tempo, Alertmanager, Authelia, Infisical) — see `ADR-009`.
- Nextcloud + MariaDB + Redis, K3s/ArgoCD/Helmfile, Netdata, Traefik — see `ADR-008`, `ADR-009`, `ADR-010`.
- Tailscale SaaS is the primary mesh; Headscale remains as legacy control plane.
