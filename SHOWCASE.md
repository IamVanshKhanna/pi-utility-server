# AutoBot — pi-utility-server Showcase

> A single Raspberry Pi 4B running 17 Docker services + one host Telegram bot, reachable privately over Tailscale. This branch is a **copy-friendly snapshot** of the project: accurate docs, screenshots, an honest self-review/rating, and concrete improvements.
>
> Snapshot date: **2026-12-30**. Base commit: `d6a0c806`.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Raspberry%20Pi%204B-red)](https://www.raspberrypi.com/)
[![Docker](https://img.shields.io/badge/docker-compose-blue)](https://docs.docker.com/compose/)
[![Access](https://img.shields.io/badge/access-Tailscale%20only-6C5CE7.svg)](https://tailscale.com/)

---

## Screenshots

Captured live on 2026-12-30 from `autobot-1.taila24d04.ts.net` (tailnet-only).

| View | Image |
|---|---|
| Homepage dashboard (dark / slate, clean header, status dots) | ![AutoBot Homepage dashboard](docs/images/dashboard.png) |
| Portfolio v2 (`:8446`, Astro) | ![Portfolio v2](docs/images/portfolio.png) |
| Writing / Blog (`:8447`, 5 posts) | ![Writing blog](docs/images/writing.png) |
| Gitea (`:8443`, 1.27.1-rootless, digest-pinned) | ![Gitea landing](docs/images/gitea.png) |
| Beszel login (`:8445`) | ![Beszel login](docs/images/beszel-login.png) |
| FileBrowser login (`:8450`) | ![FileBrowser login](docs/images/filebrowser-login.png) |

---

## What it actually is

**Hardware:** Raspberry Pi 4B (4 GB), 2 TB SATA SSD on USB 3.0, Debian aarch64, ~5 W idle. Hostname `AutoBot`; Tailscale IP `100.84.60.109`; tailnet hostname `autobot-1.taila24d04.ts.net`.

**Access model (honest):**
- Every web dashboard is **Tailscale-only** via `tailscale serve` (12 HTTPS routes on the tailnet).
- LAN `192.168.68.63` is **SSH + Samba only** — no dashboards on the LAN.
- SSH is key-only; the laptop key has a passphrase; owner-only TinyBot by Telegram chat ID.

**Design history:** started as a ~30-container, two-node exploration, then deliberately pruned (see `pi/docs/ADR-009-windows-stack-retirement.md` and `ADR-010-consolidation-hardening.md`). What remains is one node, 12 compose groups, 17 containers, and one host systemd bot.

### Live services (2026-12-30)

| Compose stack | Container(s) | Role |
|---|---|---|
| `portal` | `portal-caddy`, `portal-homepage`, `portal-filebrowser`, `portal-socket-proxy` | Local reverse proxy, dark dashboard, read-only NAS browser, Docker socket guard |
| `network` | `pihole`, `unbound` | DNS ad-blocking (~92k gravity domains) + recursive resolver |
| `gitops` | `gitea` | Self-hosted git (12 repos under `/vansh/`), digest-pinned `1.27.1-rootless` |
| `apps` | `vaultwarden` | Bitwarden-compatible encrypted password vault |
| `monitoring` | `beszel`, `beszel-agent` | Host + container metrics |
| `uptime-kuma` | `uptime-kuma` | HTTP uptime monitors and history |
| `nas` | `samba`, `syncthing` | LAN SMB shares (incl. Mac Time Machine share) + private device sync |
| `headscale` | `headscale` | Self-hosted Tailscale-compatible control plane (legacy; Tailscale SaaS is primary) |
| `bandwidth` | `honeygain` | Passive bandwidth sharing, `unless-stopped` |
| `portfolio` | `portfolio` | Portfolio v2 (Astro) |
| `vansh-portfolio` | `vansh-portfolio` | Writing / blog (5 posts); job-search aggregates kept as archive |

Host service: **TinyBot v2.3** (`/etc/systemd/system/tinybot.service`) — owner-only Telegram ops bot, plain-English replies, bold labels only, no italics; exact running copy is versioned at `pi/tinybot/pi/tinybot.py` (commit `d6a0c806`).

### Tailscale Serve routes (all `tailnet only`)

| Port | Backend | Service |
|---|---|---|
| root (443) | `127.0.0.1:3000` | Homepage dashboard |
| 8443 | `127.0.0.1:8087` | Gitea |
| 8444 | `127.0.0.1:8082` | Uptime Kuma |
| 8445 | `127.0.0.1:8092` | Beszel |
| 8446 | `127.0.0.1:8090` | Portfolio v2 |
| 8447 | `127.0.0.1:8091` | Writing / Blog |
| 8448 | `127.0.0.1:8053` | Pi-hole |
| 8449 | `127.0.0.1:8086` | Headscale API |
| 8450 | `127.0.0.1:9080` | FileBrowser |
| 8451 | `127.0.0.1:7681` | ttyd web terminal (basic auth) |
| 8452 | `127.0.0.1:8081` | Vaultwarden |
| 8453 | `127.0.0.1:8384` | Syncthing |

### Backup & recovery

- **Local restic:** `/mnt/nas/backup/restic-repo`, 293 snapshots, `restic check --read-data-subset=5%` = no errors.
- **Off-site Backblaze B2:** capped `~/bin/offsite-backup.sh` (cron 04:15), 14 snapshots, **88.6 MiB stored / 160.9 MiB uncompressed** — well inside B2 free tier. Excludes the 48 GiB Mac `Videos` folder and the 49 GiB local restic repo by design.
- **Restore drill (B1):** completed successfully; runbook at `pi/docs/restore-runbook.md`.
- `pi/scripts/backup.sh` handles the local repo (`B2_ENABLED=false` by design); B2 is the separate capped job.

---

## Honest review & rating

Full write-up: [`docs/REVIEW-AND-RATING-2026-12-30.md`](docs/REVIEW-AND-RATING-2026-12-30.md).

| Category | Score | Why |
|---|---|---|
| Architecture & scope discipline | **9/10** | Deliberate pruning from ~30 containers to 17; clear stack separation; ADRs explain retirements |
| Security & secret hygiene | **7/10** | No secrets in git, key-only SSH, owner-only bot, digest-pinned images; docked for exposed credentials still pending rotation and 3 old `.env.bak-*` files on host |
| Reliability & recovery | **9/10** | Local + capped off-site restic, verified restore drill, Uptime Kuma/Beszel; Tailscale-IP startup dependency removed on 2026-12-30 |
| Documentation & honesty | **9/10** | Accurate service list, 12 routes, honest access wording, live screenshots, GitHub review |
| Reproducibility / copyability | **8/10** | Compose stacks + `.env.example` + ADRs + 3-job CI; docked only for Pi-specific `/mnt/nas` and `~/.secrets` paths |

**Overall: 8.4 / 10** (after the 2026-12-30 hardening pass) — a solid, well-documented single-board homelab with real operational scars and clear next fixes.

### Key findings (what this branch fixes vs. flags)

**Fixed in this branch**
1. Rewrote `README.md`, `docs/README.md`, `docs/architecture.md` to match the live system (removed stale Netdata/Traefik/Windows-stack claims).
2. Fixed two broken Homepage icons (`si-samba` → `mdi-nas`, `mdi-cash-network` → `mdi-cash-clock`) that returned 404 from jsDelivr.
3. Added `*.bak-*` to `.gitignore` so local backup scratch stays out of clones.
4. Attached 6 fresh screenshots.
5. Base `main` already synced the exact running TinyBot v2.3 source (`d6a0c806`) and added the Samba Time Machine share (`32ffee92`).

**Flagged for the owner (not fixed here because they need decisions or secret entry)**
- **P0 — Pending credential rotations:** Telegram bot token, Pi-hole web password, B2 application key, Gitea write token, Honeygain password; plus shred 3 old `.secrets/pi-utility-server.env.bak-*` copies. Helper installed on Pi: `~/bin/rotate-exposed-secret.sh` (values entered via `read -s`).
- **P0 ✅ Fixed — Tailscale-IP hard-binds:** 6 compose files bound `100.84.60.109:<port>`, causing a ~14 h silent outage on 2026-12-29. Replaced with loopback / `proxy`-network-only binds and `0.0.0.0:22000` for Syncthing peers; all 12 routes verified.
- **P1 — Label honesty:** Homepage still labels Headscale API as "Legacy control plane (retire)" while the container runs; decide retire vs. relabel.
- **P1 — Disk hygiene:** 48 GiB Mac `Videos` + 49 GiB local restic repo = 97% of used disk; Uptime Kuma DB is 222 MiB.
- **P1 — Secret scanning in CI:** add gitleaks/trufflehog to the public repo before future pushes.
- **P2 — Human-friendly container names:** e.g. `portal-homepage` → `homepage`, `portal-filebrowser` → `filebrowser`, `portal-socket-proxy` → `socket-proxy`, `portal-caddy` → `caddy`, `vansh-portfolio` → `writing`, with staged recreate and reference updates.

---

## Copy & adapt this project

Anyone can clone this branch and adapt it — **no secrets are included**.

```bash
git clone https://github.com/IamVanshKhanna/pi-utility-server.git
cd pi-utility-server
pi/scripts/bootstrap.sh --check          # see which keys are missing
pi/scripts/bootstrap.sh                  # generates 8 local secrets into .env (0600), no values printed
# Fill in remaining external credentials locally (never commit .env):
#   TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, ADMIN_CHAT_IDS, GITEA_PUSH_TOKEN,
#   B2_ACCOUNT_ID/KEY/BUCKET (if B2_ENABLED=true), HG_EMAIL/HG_PASSWORD (if Honeygain used)
# Or: pi/scripts/bootstrap.sh --prompt-external   (silent input, values never echoed)
```

Prerequisites: Debian/Ubuntu arm64 or amd64 host, Docker Engine + Compose plugin, Tailscale account (or adapt the `tailscale serve` commands to your own reverse proxy), 2 TB-class storage recommended for backups/NAS.

```bash
# Start core stacks (order matters: network/proxy first, then apps)
for s in network portal nas gitops apps monitoring uptime-kuma headscale bandwidth portfolio vansh-portfolio; do
  docker compose --env-file /home/vansh/.secrets/pi-utility-server.env \
    -f "pi/stacks/$s/docker-compose.yml" up -d
done

# Publish privately on your tailnet (replace hostname with yours)
tailscale serve --bg --https=443 / http://127.0.0.1:3000
tailscale serve --bg --https=8443 / http://127.0.0.1:8087
# ... remaining routes listed in SHOWCASE.md
```

**Adapt before running:** adjust `/mnt/nas/*` paths in `pi/stacks/nas/docker-compose.yml` and `pi/scripts/backup.sh`, set `DOMAIN`, generate fresh `VAULTWARDEN_ADMIN_TOKEN` / `PIHOLE_WEBPASSWORD` / `SAMBA_PASSWORD`, and set up your own B2 bucket or disable `B2_ENABLED`.

See [`pi/docs/SETUP_GUIDE.md`](pi/docs/SETUP_GUIDE.md), [`pi/docs/ENDPOINTS.md`](pi/docs/ENDPOINTS.md), and [`pi/docs/restore-runbook.md`](pi/docs/restore-runbook.md) for operational detail (some older notes reflect prior iterations; `SHOWCASE.md` is the current source of truth).

---

## How to verify (for anyone copying)

```bash
pi/scripts/status-report.sh > evidence/verification-$(date +%F).md
PI_ENV_FILE=/home/vansh/.secrets/pi-utility-server.env \
  pi/scripts/backup-restore-test.sh evidence/verification-$(date +%F).md
```

`status-report.sh` redacts IPs and prints no env values or secrets; `backup-restore-test.sh` restores one small file from the latest restic snapshot and byte-compares it. CI validates all 11 compose files and lints shell scripts on push/PR.

---

MIT License — Copyright (c) 2026 Vansh Khanna.
