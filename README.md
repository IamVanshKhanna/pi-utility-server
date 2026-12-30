# pi-utility-server

> Always-on Raspberry Pi 4B utility platform: self-hosted Tailscale access, git, secrets, DNS/ad-blocking, file sync & shares, monitoring, dashboards, backups, and personal sites — one node, 17 containers, one host Telegram bot.
>
> **This branch (`showcase/project-copy`)** is a clean, copyable showcase with screenshots, an honest self-review/rating, and concrete improvements. Start with [`SHOWCASE.md`](SHOWCASE.md).

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Raspberry%20Pi%204B-red)](https://www.raspberrypi.com/)
[![Docker](https://img.shields.io/badge/docker-compose-blue)](https://docs.docker.com/compose/)
[![Access](https://img.shields.io/badge/access-Tailscale%20only-6C5CE7.svg)](https://tailscale.com/)

---

![AutoBot Homepage dashboard](docs/images/dashboard.png)

*Homepage dashboard — dark theme (`theme: dark`, `color: slate`, `headerStyle: clean`, `statusStyle: dot`).*

---

## Highlights

- **One board, 12 compose stacks:** `portal`, `network`, `gitops`, `apps`, `monitoring`, `uptime-kuma`, `nas`, `headscale`, `bandwidth`, `portfolio`, `vansh-portfolio`, plus host systemd TinyBot.
- **Private by default:** all 12 web routes are **Tailscale Serve `tailnet only`**; LAN `192.168.68.63` is **SSH + Samba only**.
- **Opinionated pruning:** from ~30 containers / two nodes down to what earns its place — recorded in [`pi/docs/ADR-009-windows-stack-retirement.md`](pi/docs/ADR-009-windows-stack-retirement.md) and [`ADR-010-consolidation-hardening.md`](pi/docs/ADR-010-consolidation-hardening.md).
- **Backup discipline:** local restic (293 snapshots, checked clean) + capped off-site Backblaze B2 (88.6 MiB stored), with a completed restore drill.
- **No secrets in git:** `.env` and `.env.*` are ignored; only `.env.example` templates are tracked.

## Current services

| Compose stack | Containers | Purpose |
|---|---|---|
| `portal` | `portal-caddy`, `portal-homepage`, `portal-filebrowser`, `portal-socket-proxy` | Local reverse proxy, dashboard, read-only NAS browser, Docker socket proxy |
| `network` | `pihole`, `unbound` | DNS filtering + recursive resolver |
| `gitops` | `gitea` | Self-hosted git (12 repos), digest-pinned `1.27.1-rootless` |
| `apps` | `vaultwarden` | Password vault |
| `monitoring` | `beszel`, `beszel-agent` | System + container metrics |
| `uptime-kuma` | `uptime-kuma` | Uptime monitoring |
| `nas` | `samba`, `syncthing` | SMB shares (incl. Mac Time Machine) + private sync |
| `headscale` | `headscale` | Self-hosted mesh control plane (legacy) |
| `bandwidth` | `honeygain` | Passive bandwidth sharing |
| `portfolio` | `portfolio` | Portfolio v2 (Astro, `:8446`) |
| `vansh-portfolio` | `vansh-portfolio` | Writing / blog (`:8447`, 5 posts) |

### Tailnet URLs (`autobot-1.taila24d04.ts.net`)

`/` Homepage · `:8443` Gitea · `:8444` Uptime Kuma · `:8445` Beszel · `:8446` Portfolio · `:8447` Writing · `:8448` Pi-hole · `:8449` Headscale API · `:8450` FileBrowser · `:8451` Web terminal · `:8452` Vaultwarden · `:8453` Syncthing

## Repository structure

```
pi-utility-server/
├── SHOWCASE.md              # screenshots, review, rating, copy guide (start here)
├── README.md                # this file
├── docs/
│   ├── images/              # live screenshots
│   ├── architecture.md      # current topology
│   ├── REVIEW-AND-RATING-2026-12-30.md
│   └── README.md            # docs index
├── pi/
│   ├── stacks/              # 11 compose stack directories
│   ├── config/              # service config + templates
│   ├── scripts/             # backups, health check, update, secrets rotation
│   ├── systemd/             # TinyBot + timer units
│   ├── tinybot/             # TinyBot v2.3 source (exact running copy)
│   └── docs/                # ADRs, setup guide, endpoints, restore runbook
├── portfolio/               # Astro portfolio source
└── .env.example             # secret template (never commit real .env)
```

## Quick start (adapt before deploying)

```bash
git clone https://github.com/IamVanshKhanna/pi-utility-server.git
cd pi-utility-server
pi/scripts/bootstrap.sh --check          # preview what needs setting
pi/scripts/bootstrap.sh                  # generates local secrets (mode 0600), never prints values
# Set the remaining external credentials in .env (Telegram, Gitea PAT, B2, Honeygain) — never commit it.
# Optional: pi/scripts/bootstrap.sh --prompt-external for silent input.
```

See [`SHOWCASE.md`](SHOWCASE.md#copy--adapt-this-project) for prerequisites, compose startup order, Tailscale Serve routes, and the known host-specific values to change first.

## Backups

```bash
# Local restic (daily cron 03:00)
0 3 * * * PI_ENV_FILE=/home/vansh/.secrets/pi-utility-server.env pi/scripts/backup.sh
# Capped off-site B2 (daily cron 04:15)
15 4 * * * /home/vansh/bin/offsite-backup.sh
```

Retention: 7 daily, 4 weekly, 6 monthly. Restore procedure: [`pi/docs/restore-runbook.md`](pi/docs/restore-runbook.md).

## How to verify

On the Pi (no secrets printed; output safe to share after IP redaction):

```bash
pi/scripts/status-report.sh
PI_ENV_FILE=/home/vansh/.secrets/pi-utility-server.env \
  pi/scripts/backup-restore-test.sh evidence/verification-$(date +%F).md
```

GitHub Actions CI (`.github/workflows/ci.yml`) runs ShellCheck on all shell scripts and validates all 11 compose files with a dummy env from `.env.example`.

## Review, rating & roadmap

Overall **8.0 / 10** with category scores, findings, and P0/P1/P2 improvements in [`docs/REVIEW-AND-RATING-2026-12-30.md`](docs/REVIEW-AND-RATING-2026-12-30.md) and [`SHOWCASE.md`](SHOWCASE.md#honest-review--rating).

## License

MIT — [`LICENSE`](LICENSE). Copyright (c) 2026 Vansh Khanna.
