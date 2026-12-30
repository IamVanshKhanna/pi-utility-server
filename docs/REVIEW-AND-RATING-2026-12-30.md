# Honest Review & Rating — AutoBot (2026-12-30)

Reviewed against the live Pi (`AutoBot`, Tailscale `100.84.60.109`), the repo at `d6a0c806`, and 6 live screenshots in [`images/`](images/).

## Scorecard

| Category | Score | Evidence |
|---|---|---|
| Architecture & scope discipline | **9 / 10** | Deliberate reduction from ~30 containers / two nodes to 17 containers / one node; 11 clean compose stacks; ADRs 001–010 document why things were retired |
| Security & secret hygiene | **7 / 10** | No `.env`/tokens/private keys in git; key-only SSH with passphrase; owner-only TinyBot by chat ID; digest-pinned images; Tailscale-only dashboards. **Deductions:** exposed credentials still pending rotation (Telegram, Pi-hole, B2, Gitea, Honeygain) and 3 old `.secrets/pi-utility-server.env.bak-*` files on host |
| Reliability & recovery | **9 / 10** | 293 local restic snapshots verified clean, capped B2 off-site (14 snapshots, 88.6 MiB stored), completed restore drill, Uptime Kuma + Beszel; Tailscale-IP startup dependency removed on 2026-12-30. **Deduction:** credential rotations still pending |
| Documentation & honesty | **9 / 10** | Refreshed: accurate services, 12 routes, honest Tailscale-only/LAN wording, live screenshots, GitHub review. **Was 5/10:** README claimed nine services, Netdata, "no reverse proxy"; `docs/architecture.md` showed Traefik + retired Windows stack |
| Reproducibility / copyability | **8 / 10** | Stacks + `.env.example` + screenshots + copy guide + 3-job CI (ShellCheck, compose validation, gitleaks). **Deductions:** `/mnt/nas` and `~/.secrets` paths are Pi-specific |

**Overall: 8.4 / 10** (was 8.0 before the 2026-12-30 hardening pass) — strong practical homelab with real operational evidence; main remaining gap is pending credential rotation.

## What went well

1. **Pruning discipline.** Very few homelabs resist adding services forever; ADR-009/010 show deliberate retirement of Nextcloud, K3s, the Windows observability stack, Netdata and Traefik.
2. **Backup realism.** Two tiers: full local restic including the 48 GiB Mac videos, plus a **capped** off-site B2 set (88.6 MiB) that stays in the free tier. A restore drill was actually performed (B1).
3. **Honest access boundary.** Tailscale Serve publishes 12 HTTPS routes to the tailnet only; the LAN address `192.168.68.63` is SSH/Samba only, and dashboard wording now says so.
4. **TinyBot restraint.** v2.3 is owner-only by Telegram chat ID, plain English, bold labels only, no italics — and the exact running file is now versioned in the repo (`d6a0c806`).
5. **Digest pinning.** Gitea, Beszel, Headscale, Syncthing, Vaultwarden and others are pinned by SHA256 digest.

## Findings & fixes

### Fixed in this branch
| # | Finding | Fix |
|---|---|---|
| F1 | `README.md` described a stale nine-service / Netdata / "no reverse proxy" system; `docs/architecture.md` showed Traefik + retired Windows stack | Rewrote both plus `docs/README.md`; added `SHOWCASE.md` as current source of truth |
| F2 | Homepage tiles `si-samba` and `mdi-cash-network` returned HTTP 404 from jsDelivr (console errors on live dashboard) | `si-samba` → `mdi-nas`, `mdi-cash-network` → `mdi-cash-clock` in `services.yaml` |
| F3 | Untracked `.bak-*` scratch files clutter `git status` in clones | Added `*.bak-*` to `.gitignore` |
| F4 | Six live screenshots were missing from the repo | Added `docs/images/*.png` (dashboard, portfolio, writing, Gitea, Beszel login, FileBrowser login) |

### Open — P0 (do first)
| # | Finding | Recommended action |
|---|---|---|
| P0-1 ✅ **FIXED 2026-12-30** | **Tailscale-IP hard-binds:** 6 compose files bound `100.84.60.109:<port>`, causing a ~14 h silent outage on 2026-12-29 ~01:27 when the Tailscale IP briefly vanished (`cannot assign requested address`, exit 255). | Removed all 6 Tailscale-IP binds: web apps now publish only on `127.0.0.1` or run solely on the `proxy` network behind `portal-caddy`; Syncthing peer port uses `0.0.0.0:22000`; duplicate Beszel bind removed. All 6 containers recreated with volumes preserved; **12/12 Tailscale routes verified**. |
| P0-2 | **Exposed credentials pending rotation:** Telegram bot token, Pi-hole web password, B2 application key, Gitea write token, Honeygain password appeared in earlier operational output; 3 old `.env.bak-*` copies still exist on Pi. | Run `~/bin/rotate-exposed-secret.sh <telegram\|pihole\|b2\|gitea\|honeygain>` (silent `read -s`, no values printed), then shred the 3 old `.env.bak-*` files. |

### Open — P1
| # | Finding | Recommended action |
|---|---|---|
| P1-1 | Homepage tile still says **"Headscale API — Legacy control plane (retire)"** while `headscale` is running and route `:8449` is served. | Decide: retire the container + route, or relabel honestly ("Headscale control plane (legacy, kept for reference)"). |
| P1-2 ✅ **FIXED 2026-12-30** | Secret scanning before public pushes was manual. | Added `gitleaks/gitleaks-action@v2` job to `.github/workflows/ci.yml` (CI now runs ShellCheck, compose validation, and gitleaks on push/PR). |
| P1-3 | Disk concentration: `/mnt/nas/backup/restic-repo` 49 GiB + `Mac_Backups/Videos` 48 GiB = ~97% of used space; Uptime Kuma DB 222 MiB. | Keep videos excluded from B2 (already done); set restic retention review and Kuma monitor history pruning if growth continues. |
| P1-4 | `portfolio/README.md` is still the unmodified Astro starter README. | Replace with project-specific portfolio notes or remove. |

### Open — P2
| # | Finding | Recommended action |
|---|---|---|
| P2-1 | Several container names are stack-prefixed (`portal-homepage`, `portal-filebrowser`, `portal-socket-proxy`, `portal-caddy`, `vansh-portfolio`), while others are clean (`gitea`, `pihole`, `samba`). | Staged, minimal rename pass: `portal-homepage` → `homepage`, `portal-filebrowser` → `filebrowser`, `portal-socket-proxy` → `socket-proxy`, `portal-caddy` → `caddy`, `vansh-portfolio` → `writing`; grep all references (`services.yaml`, `Caddyfile`, `docker.yaml`, scripts, docs) before recreating, verify 12 routes. |
| P2-2 | Daily health summary / TinyBot wording and widget labels evolve separately from repo docs. | Keep a single `docs/services.yaml` source of truth for labels and generate Homepage config from it. |

## Verification performed for this review

- All 17 containers `Up`; all 12 Tailscale Serve routes return expected codes (`200`, `302` login, `401` ttyd, `404` Pi-hole root) — re-verified after the 2026-12-30 bind hardening.
- `restic check --read-data-subset=5%` on 293 local snapshots: `no errors were found`.
- Off-site B2: 14 snapshots, newest 2026-12-29 04:15, 88.6 MiB stored.
- GitHub `main` = `d6a0c806`, with `backup-pre-reconcile-20261230` preserving previous head `cc4b5f95`.
- Live browser capture of 6 screenshots; console check caught the two icon 404s fixed here.
