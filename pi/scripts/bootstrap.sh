#!/usr/bin/env bash
# bootstrap.sh - Idempotent first-run setup for pi-utility-server.
#
# Generates local secrets, derives host paths, and prepares the Docker network
# so a fresh clone can be brought up without hand-editing ~15 values.
#
# Safe by design:
#   * Never overwrites a value that is already set (only fills placeholders).
#   * Never prints secret values - only variable names and counts.
#   * Writes the .env file with mode 0600 via an atomic rename.
#   * Does not touch running containers, existing data, or /home/vansh/.secrets.
#
# Usage:
#   pi/scripts/bootstrap.sh                    # generate local secrets + defaults
#   pi/scripts/bootstrap.sh --check            # report missing/placeholder keys only
#   pi/scripts/bootstrap.sh --prompt-external  # also silently prompt for external keys
#   pi/scripts/bootstrap.sh --skip-docker      # skip Docker network creation
#   PI_ENV_FILE=/path/to/env pi/scripts/bootstrap.sh
#   DOMAIN=autobot-1.tailXXXX.ts.net pi/scripts/bootstrap.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
TEMPLATE="${ROOT_DIR}/.env.example"
ENV_FILE="${PI_ENV_FILE:-${ROOT_DIR}/.env}"

CHECK_ONLY=0
PROMPT_EXTERNAL=0
SKIP_DOCKER=0
for arg in "$@"; do
  case "$arg" in
    --check) CHECK_ONLY=1 ;;
    --prompt-external) PROMPT_EXTERNAL=1 ;;
    --skip-docker) SKIP_DOCKER=1 ;;
    -h|--help)
      grep '^#' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *) echo "Unknown option: $arg (use --help)" >&2; exit 2 ;;
  esac
done

[[ -f "$TEMPLATE" ]] || { echo "ERROR: template not found: $TEMPLATE" >&2; exit 1; }

PLACEHOLDERS='^(change-me|REPLACE_WITH_.*|your_chat_id_here|)$'

rand_hex() {
  openssl rand -hex "${1:-24}"
}

# Keys that can be generated locally with no external service involved.
GENERATED_KEYS=(
  PIHOLE_WEBPASSWORD
  VAULTWARDEN_ADMIN_TOKEN
  SAMBA_PASSWORD
  HEADSCALE_API_KEY
  BESZEL_PASSWORD
  BESZEL_UNIVERSAL_TOKEN
  BESZEL_HUB_KEY
  RESTIC_PASSWORD
)

# Keys that require credentials from an external service or owner input.
EXTERNAL_KEYS=(
  GITEA_PUSH_TOKEN
  TELEGRAM_BOT_TOKEN
  TELEGRAM_CHAT_ID
  ADMIN_CHAT_IDS
  B2_ACCOUNT_ID
  B2_ACCOUNT_KEY
  B2_BUCKET
  HG_EMAIL
  HG_PASSWORD
)

is_placeholder() {
  [[ "$1" =~ $PLACEHOLDERS ]]
}

# Read current values (if any) without printing them.
declare -A CURRENT=()
if [[ -f "$ENV_FILE" ]]; then
  while IFS='=' read -r key val || [[ -n "$key" ]]; do
    [[ -z "$key" || "$key" == \#* ]] && continue
    CURRENT["$key"]="$val"
  done < "$ENV_FILE"
fi

if (( CHECK_ONLY )); then
  echo "Env file: $ENV_FILE"
  echo "Locally generated keys: $(printf '%s ' "${GENERATED_KEYS[@]}" | tr -s ' ')"
  echo "External credentials still to set:"
  for key in "${EXTERNAL_KEYS[@]}"; do
    if [[ -z "${CURRENT[$key]:-}" ]] || is_placeholder "${CURRENT[$key]}"; then
      echo "  - $key"
    fi
  done
  exit 0
fi

# Derive safe defaults for non-secret settings.
DEFAULT_TZ="${TZ:-$(cat /etc/timezone 2>/dev/null || echo UTC)}"
DEFAULT_PUID="${PUID:-1000}"
DEFAULT_PGID="${PGID:-1000}"
DEFAULT_BACKUP_DIR="${BACKUP_DIR:-/mnt/nas/backup}"
DEFAULT_RESTIC_CACHE_DIR="${RESTIC_CACHE_DIR:-${DEFAULT_BACKUP_DIR}/restic-cache}"
DEFAULT_DOMAIN="${DOMAIN:-}"
if [[ -z "$DEFAULT_DOMAIN" ]]; then
  DEFAULT_DOMAIN="$(tailscale status --json 2>/dev/null \
    | python3 -c 'import json,sys
try:
    s=json.load(sys.stdin).get("Self",{})
    print(s.get("DNSName","").rstrip("."))
except Exception:
    pass' 2>/dev/null || true)"
fi
[[ -n "$DEFAULT_DOMAIN" ]] || DEFAULT_DOMAIN="autobot-1.tailYOUR_TAILNET.ts.net"

# Generate local secrets once, reusing any already-set values.
declare -A FILL=()
for key in "${GENERATED_KEYS[@]}"; do
  if [[ -z "${CURRENT[$key]:-}" ]] || is_placeholder "${CURRENT[$key]}"; then
    FILL["$key"]="$(rand_hex 24)"
  else
    FILL["$key"]="${CURRENT[$key]}"
  fi
done
# Homepage Pi-hole widget must use the same password as the Pi-hole API.
FILL[PIHOLE_KEY]="${FILL[PIHOLE_WEBPASSWORD]}"

FILL[TZ]="$DEFAULT_TZ"
FILL[PUID]="$DEFAULT_PUID"
FILL[PGID]="$DEFAULT_PGID"
FILL[BACKUP_DIR]="$DEFAULT_BACKUP_DIR"
FILL[RESTIC_CACHE_DIR]="$DEFAULT_RESTIC_CACHE_DIR"
FILL[DOMAIN]="${DOMAIN:-$DEFAULT_DOMAIN}"
FILL[RESTIC_REPOSITORY]="${RESTIC_REPOSITORY:-${DEFAULT_BACKUP_DIR}/restic-repo}"
FILL[BESZEL_EMAIL]="${BESZEL_EMAIL:-${CURRENT[BESZEL_EMAIL]:-admin@example.com}}"

if (( PROMPT_EXTERNAL )); then
  echo "External credentials (Enter to skip; values are never printed):"
  for key in "${EXTERNAL_KEYS[@]}"; do
    if [[ -z "${CURRENT[$key]:-}" ]] || is_placeholder "${CURRENT[$key]}"; then
      read -rsp "  $key: " value
      echo >&2
      if [[ -n "$value" ]]; then
        FILL["$key"]="$value"
      fi
      unset value
    fi
  done
fi

# Write atomically with restrictive permissions; preserve existing values.
TMP="$(mktemp "${ENV_FILE}.bootstrap.XXXXXX")"
chmod 600 "$TMP"
generated=0
while IFS= read -r line || [[ -n "$line" ]]; do
  if [[ "$line" =~ ^([A-Za-z_][A-Za-z0-9_]*)=(.*)$ ]]; then
    key="${BASH_REMATCH[1]}"
    old="${BASH_REMATCH[2]}"
    if [[ -n "${CURRENT[$key]:-}" ]] && ! is_placeholder "${CURRENT[$key]}"; then
      value="${CURRENT[$key]}"
    elif [[ -n "${FILL[$key]:-}" ]]; then
      value="${FILL[$key]}"
      if [[ " ${GENERATED_KEYS[*]} " == *" $key "* ]]; then
        generated=$((generated + 1))
      fi
    else
      value="$old"
    fi
    printf '%s=%s\n' "$key" "$value" >> "$TMP"
  else
    printf '%s\n' "$line" >> "$TMP"
  fi
done < "$TEMPLATE"

# Keep any extra keys the user added to their existing env file.
for key in "${!CURRENT[@]}"; do
  if ! grep -q "^${key}=" "$TMP"; then
    printf '%s=%s\n' "$key" "${CURRENT[$key]}" >> "$TMP"
  fi
done

mv "$TMP" "$ENV_FILE"
echo "Prepared $ENV_FILE (mode 0600); generated $generated local secret(s), values not shown."

# Non-destructive host preparation.
if (( ! SKIP_DOCKER )) && command -v docker >/dev/null 2>&1; then
  if docker network inspect proxy >/dev/null 2>&1; then
    echo "Docker network 'proxy': already present"
  else
    docker network create proxy >/dev/null
    echo "Docker network 'proxy': created"
  fi
fi

if (( ! SKIP_DOCKER )); then
  dropin="/etc/systemd/system/docker.service.d/docker-after-tailscaled.conf"
  if [[ -f "$dropin" ]]; then
    echo "systemd drop-in: already present"
  elif command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
    sudo -n mkdir -p "$(dirname "$dropin")"
    sudo -n tee "$dropin" >/dev/null < "${ROOT_DIR}/pi/config/systemd/docker-after-tailscaled.conf"
    sudo -n systemctl daemon-reload
    echo "systemd drop-in: installed (Docker waits for tailscaled)"
  else
    echo "systemd drop-in: skipped (install manually: pi/config/systemd/docker-after-tailscaled.conf)"
  fi
fi

echo
echo "Still required from external services (set in $ENV_FILE, never commit):"
for key in "${EXTERNAL_KEYS[@]}"; do
  if [[ -z "${FILL[$key]:-}" ]] && { [[ -z "${CURRENT[$key]:-}" ]] || is_placeholder "${CURRENT[$key]}"; }; then
    echo "  - $key"
  fi
done
echo
echo "Next: set Tailscale Serve routes, then start stacks in dependency order."
echo "  pi/scripts/status-report.sh    # shareable health evidence"
echo "  pi/scripts/backup.sh           # first snapshot before exposing anything"
