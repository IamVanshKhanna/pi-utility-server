# GitHub Repository Review & Rating — 2026-12-30

Reviewed live: `https://github.com/IamVanshKhanna/pi-utility-server` (public, MIT).

## Scorecard

| Category | Score | Evidence |
|---|---|---|
| Presentation & discoverability | **7 / 10** | MIT license, 4 relevant topics (`homelab`, `raspberry-pi`, `docker-compose`, `headscale`), concise description, 1 fork. **Deductions:** empty homepage field, 0 stars, README was stale until the showcase refresh (`10954e05`), no badges beyond license/platform/docker |
| Branch & PR hygiene | **5 / 10** | `main` reconciled with Pi/Gitea and backup branch `backup-pre-reconcile-20261230` preserves old head `cc4b5f95`. **Deductions:** one open PR (#1, 16 commits, 56 files, +9,911/−394) from a parallel history that conflicts with current `main`; backup branch also left visible on public repo |
| Secret & supply-chain safety | **8 / 10** | Public repo scanned: no tokens, `.env`, or private keys in `main` or the 17 reconciled commits; `app.ini.template` uses `REPLACE_WITH_*` placeholders; images digest-pinned. **Deductions:** no automated secret scanning or CI on `main` before this review; PR #1 adds CI (now selectively merged) |
| Operational credibility | **8 / 10** | 12 ADRs, restore runbook, setup/troubleshooting docs, verification/restore-test scripts (selectively merged from PR #1), 6 live screenshots after `10954e05` |
| Sync with Pi/Gitea | **9 / 10** | GitHub `main` synced with local/Gitea (`b23f2b52` at time of review; hardening commit to follow); PR #1's useful CI/evidence scripts selectively merged |

**Overall GitHub rating: 8.2 / 10** (becomes **8.7 / 10** once PR #1 is closed as superseded and the old `backup-pre-reconcile-20261230` branch is deleted or hidden).

## What's left on GitHub

| Ref / item | State | Recommendation |
|---|---|---|
| `main` | `d6a0c806`, 1 commit behind local/Gitea `10954e05` | Push `10954e05` with PAT (requires owner action) |
| PR #1 `feature/verification-evidence-ci` | Open, "Do not merge without review", 56 files from diverged history | **Do not merge wholesale** — it would revert the showcase README, `.gitignore`, compose fixes and add a 7,090-line old `package-lock.json`. Its 3 valuable additions (`.github/workflows/ci.yml`, `pi/scripts/status-report.sh`, `pi/scripts/backup-restore-test.sh`) were selectively merged into `main` in commit `<pending>`. Close PR #1 as superseded. |
| `backup-pre-reconcile-20261230` | Preserves old GitHub head `cc4b5f95` | Keep until comfortable, then delete (it's a public backup of superseded history; full local bundle exists off-GitHub in `~/autobot-backups/autobot-pre-github-20261230-020133/`) |
| `feature/verification-evidence-ci` branch | Same as PR #1 | Delete after closing PR #1 |
| GitHub Actions CI | Added from PR #1 (ShellCheck + `docker compose config` on all 11 stacks) | Now active on `main` once pushed; verified locally: **11/11 compose files pass** with dummy env |
| Repo website / homepage | Empty | Optional: set to a GitHub Pages showcase or Writing site URL |

## Review notes

- **Public by design:** no secrets found in public history that would be pushed by `10954e05`; secret scan of the showcase diff showed only the doc-mentioned Tailscale CGNAT IP.
- **CI correctness:** `.github/workflows/ci.yml` builds a dummy env from `pi/.env.example`, validates every `pi/stacks/*/docker-compose.yml`, and runs ShellCheck on all shell scripts — safe, no secrets needed in Actions.
- **PR #1 wording:** the PR body itself says "Do not merge without review" — selective merge respects that.
- **Contribution hygiene:** `.github/PULL_REQUEST_TEMPLATE.md` exists; consider adding branch protection on `main` + required CI check before making the repo fork-friendly.
