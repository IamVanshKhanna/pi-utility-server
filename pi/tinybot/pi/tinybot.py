#!/usr/bin/env python3
"""TinyBot v2.3 - framed, formatted, read-only Pi assistant. stdlib only, owner-only."""
import json, os, subprocess, urllib.request, urllib.parse, time, re, datetime, uuid, mimetypes, glob, html, traceback

ERROR_LOG = os.path.expanduser("~/raspi-devops-homelab/tinybot/tinybot-error.log")

def log_error(where, exc):
    try:
        with open(ERROR_LOG, "a") as f:
            f.write(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + " " + where + " "
                    + type(exc).__name__ + ": " + str(exc)[:200] + "\n")
    except Exception:
        pass

def load_env():
    env = {}
    p = os.path.expanduser("~/.secrets/pi-utility-server.env")
    for line in open(p):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line: continue
        k, _, v = line.partition("=")
        env[k] = v.strip().strip('"').strip("'")
    return env

ENV = load_env()
TOKEN = ENV.get("TELEGRAM_BOT_TOKEN", "")
ALLOWED = {x.strip() for x in ENV.get("ADMIN_CHAT_IDS", "").split(",") if x.strip()} or {ENV.get("TELEGRAM_CHAT_ID", "")}
API = "https://api.telegram.org/bot" + TOKEN
TSNAME = "autobot-1.taila24d04.ts.net"
TS = "https://" + TSNAME
STATE = {"chats": 0, "msgs": 0}
FILES = os.path.expanduser("~/raspi-devops-homelab/tinybot/files")
PRESETS = {"auto": "7", "25": "1", "50": "2", "75": "3", "100": "4", "off": "5"}
ACCESS = {
    "portal-caddy": "TS :443   dashboard",
    "portal-homepage": "TS :443   dashboard",
    "gitea": "TS :8443  git",
    "uptime-kuma": "TS :8444  uptime",
    "beszel": "TS :8445  metrics",
    "portfolio": "TS :8446  site v2",
    "vansh-portfolio": "TS :8447  writing",
    "pihole": "TS :8448  DNS",
    "headscale": "TS :8449  legacy",
    "portal-filebrowser": "TS :8450  files",
    "vaultwarden": "TS :8452  vault",
    "syncthing": "TS :8453  sync",
    "honeygain": "no UI (running)",
    "samba": "LAN smb://autobot-1",
    "unbound": "internal DNS",
    "portal-socket-proxy": "internal",
    "beszel-agent": "internal",
}

def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def api(method, **params):
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(urllib.request.Request(API + "/" + method, data=data), timeout=35) as r:
        return json.load(r)

def send(chat, text, parse_mode="HTML"):
    p = {"chat_id": chat, "text": text[:4000]}
    if parse_mode: p["parse_mode"] = parse_mode
    return api("sendMessage", **p)

def send_file(chat, path, caption=""):
    boundary = uuid.uuid4().hex
    fn = os.path.basename(path)
    with open(path, "rb") as f: data = f.read()
    parts = []
    for k, v in [("chat_id", chat), ("caption", caption[:1000]), ("parse_mode", "HTML")]:
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    mime = mimetypes.guess_type(fn)[0] or "application/octet-stream"
    parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{fn}"\r\n'
                  f'Content-Type: {mime}\r\n\r\n').encode() + data + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(API + "/sendDocument", data=b"".join(parts),
        headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)

def run(cmd, t=25):
    try:
        o = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=t)
        return (o.stdout + o.stderr).strip()
    except Exception as e:
        return "error: " + str(e)

def kv(pairs):
    """[(label, value), ...] -> bold-label HTML lines."""
    return "\n".join("<b>" + esc(label) + ":</b> " + str(val) for label, val in pairs)

def backup_info():
    logs = []
    for d in ("/mnt/nas/backup/logs", "/mnt/nas/02. shared/01. PI Files/01. pi-utility-server/backup/logs"):
        if os.path.isdir(d):
            logs += [os.path.join(d, x) for x in os.listdir(d)]
    logs = [x for x in logs if os.path.isfile(x)]
    last = "unknown"
    if logs:
        newest = max(logs, key=os.path.getmtime)
        age = int((time.time() - os.path.getmtime(newest)) / 3600)
        last = "within last " + str(age) + "h"
    times = []
    for line in run("crontab -l 2>/dev/null").splitlines():
        line = line.strip()
        if not line or line.startswith("#"): continue
        if not re.search(r"backup|offsite", line, re.I): continue
        f = line.split(None, 5)
        if len(f) >= 2 and re.fullmatch(r"[\d*,/]+", f[0]) and re.fullmatch(r"[\d*,/]+", f[1]):
            times.append(f[1].zfill(2) + ":" + f[0].zfill(2))
    cron = run("systemctl is-active cron 2>/dev/null") or "unknown"
    return last, (", ".join(sorted(set(times))) or "cron"), cron

def access_note():
    """Bold labels only; the text after each label stays plain."""
    return ("<b>Phone / laptop:</b> install Tailscale, then open the URL above.\n"
            "<b>Home LAN fallback:</b> dashboard is NOT on the LAN — use Tailscale. "
            "The LAN IP is only for SSH and Samba.")

def stopped_info():
    """Numbered stopped containers: when, exit code and why — no italics."""
    out = run("docker ps -a --filter status=exited --format "
              "'{{.Names}}\t{{.Status}}' | sort")
    rows = []
    for i, line in enumerate(out.splitlines(), 1):
        parts = line.split("\t")
        if not parts or not parts[0]: continue
        name = parts[0]
        status = parts[1] if len(parts) > 1 else "unknown"
        detail = run("docker inspect --format "
                     "'{{.State.ExitCode}}|{{.State.Error}}|{{.State.OOMKilled}}|{{.State.FinishedAt}}' " + name)
        f = detail.split("|")
        code = f[0] if f and f[0] else "?"
        err = f[1] if len(f) > 1 else ""
        oom = f[2] if len(f) > 2 else ""
        fin = f[3] if len(f) > 3 else ""
        when = "unknown"
        if fin and fin[:4].isdigit():
            try: when = datetime.datetime.fromisoformat(fin).strftime("%Y-%m-%d %H:%M")
            except Exception: when = fin[:16]
        why = "out of memory" if oom == "true" else (err or ("clean exit (0)" if code == "0" else "exited with code " + code))
        rows.append(str(i) + ". <b>" + esc(name) + "</b> | when: " + when + " | why: " + esc(why))
    if not rows: return "<b>Stopped containers:</b> none"
    return "<b>Stopped containers (" + str(len(rows)) + ")</b>\n" + "\n".join(rows)

def cmd_health():
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S %Z").strip()
    temp = run("vcgencmd measure_temp 2>/dev/null | sed \"s/temp=//;s/'//g;s/C//i\"") or "n/a"
    thr = run("vcgencmd get_throttled 2>/dev/null | sed 's/throttled=//'") or "n/a"
    thr_h = "clean" if thr == "0x0" else thr
    load = run("uptime | sed 's/.*load average: //'")
    mem = run("free -m | awk 'NR==2{printf \"%d/%d MB (%d%%)\", $3, $2, int($3*100/$2)}'")
    root = run("df -h / | tail -1 | awk '{printf \"%s used (%s)\", $3, $5}'")
    nas = run("df -h /mnt/nas 2>/dev/null | tail -1 | awk '{print $5}'")
    c = run("docker ps --format '{{.Names}}' | wc -l")
    h = run("docker ps --filter health=healthy --format '{{.Names}}' | wc -l")
    lan = run("hostname -I | tr ' ' '\\n' | grep -m1 '^192\\.168\\.'") or "n/a"
    last, times, cron = backup_info()
    pre = ("┌─📊 PI HEALTH ─────────────────────\n"
           "│  " + ts + "\n"
           "└───────────────────────────────────")
    return ("<pre>" + esc(pre) + "</pre>\n" +
        kv([("Host", "<b>AutoBot</b>"), ("Uptime", esc(run("uptime -p | sed 's/^up //'"))),
            ("CPU Temp", "<b>" + temp + "°C</b>  ·  throttle: " + thr_h),
            ("Load 1/5/15", esc(load)),
            ("Memory", esc(mem)), ("Root disk", esc(root)), ("NAS disk", esc(nas or "n/a")),
            ("Containers", "<b>" + str(c) + "</b> running · " + h + " healthy")]) +
        "\n\n<b>🌐 CONNECT — one way, home or away</b>\n" +
        '<a href="' + TS + '/">' + TS + "/</a>\n" +
        "<b>Phone / laptop:</b> install Tailscale, then open the URL above.\n" +
        "<b>Home LAN fallback:</b> dashboard is NOT on LAN — use Tailscale; " + lan + " is SSH/Samba only.\n" +
        "───────────────────────────────────\n" +
        "💾 <b>Last backup:</b> " + last +
        "\n⏰ <b>Next scheduled:</b> " + times + " (cron " + cron + ")" +
        "\nGuide for any device: /guide")

def cmd_docker():
    out = run("docker ps --format '{{.Names}}\t{{.Ports}}' | sort")
    rows = []
    for line in out.splitlines():
        if "\t" not in line: continue
        name, ports = line.split("\t", 1)
        pub = sorted({m.group(1) for m in re.finditer(r":(\d+)->", ports)}, key=int)
        ports_s = ", ".join(pub) if pub else "internal"
        acc = ACCESS.get(name, "internal")
        rows.append((name[:16], ports_s[:16], acc[:26]))
    pre = ["┌─🐳 CONTAINERS ── active: " + str(len(rows)) + " " + "─" * 8,
           "│ #  NAME               PORTS             ACCESS"]
    for i, (n, p, a) in enumerate(rows, 1):
        pre.append("│ " + str(i).rjust(2) + "  " + n.ljust(19) + p.ljust(18) + a)
    pre.append("└" + "─" * 52)
    return ("<pre>" + esc("\n".join(pre)) + "</pre>\n\n" +
            stopped_info() + "\n\n" +
            "<b>Connect:</b> https://" + TSNAME + " — " + access_note())

def cmd_fan(arg=""):
    t = run("vcgencmd measure_temp 2>/dev/null | sed \"s/temp=//;s/'//g;s/C//i\"") or "n/a"
    svc = run("systemctl is-active deskpi 2>/dev/null") or "unknown"
    if arg:
        p = arg.lower().strip()
        if p not in PRESETS:
            return "Unknown preset. Use: /fan auto | 25 | 50 | 75 | 100 | off"
        out = run("echo " + PRESETS[p] + " | sudo -n /usr/bin/deskpi-config 2>&1 | tail -1", t=30)
        return ("<pre>┌─🌡️ FAN SET ──────────────────\n"
                "│ mode:   " + p.upper() + "\n│ temp:   " + t + "°C\n└───────────────────────────────</pre>\n" +
                esc(out) + "\nUse /fan auto to return to automatic control")
    return ("<pre>┌─🌡️ FAN ──────────────────────\n"
            "│ temp:     " + t + "°C\n│ daemon:   " + svc + " (DeskPi)\n"
            "│ control:  automatic (temp bands)\n└───────────────────────────────</pre>\n" +
            "Control: /fan auto | 25 | 50 | 75 | 100 | off")

def cmd_search(q):
    if not q: return "Usage: /search <query>"
    try:
        url = "https://lite.duckduckgo.com/lite/?q=" + urllib.parse.quote(q)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        body = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "ignore")
        items, seen = [], set()
        for href, title in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', body, re.S):
            m = re.search(r"uddg=([^&]+)", href)
            if not m: continue
            link = urllib.parse.unquote(m.group(1))
            if link in seen or "duckduckgo.com/y.js" in link: continue
            label = re.sub("<[^>]+>", "", title).strip()
            if len(label) < 4: continue
            seen.add(link)
            items.append("<b>" + str(len(items)+1) + ". " + esc(html.unescape(label)) + "</b>\n" + esc(link))
            if len(items) >= 3: break
        if not items: return "No results found for that query."
        return "🔎 <b>Web search</b> — " + esc(q) + "\n\n" + "\n\n".join(items)
    except Exception as e:
        return "Search failed: " + esc(str(e)[:120])

def cmd_guide(chat):
    out = []
    for f, cap in [(os.path.join(FILES, "Portal-Access-and-Credentials-Report-2026-12-11.pdf"),
                    "<b>Connection guide</b> — every URL, account map, rotation steps"),
                   (os.path.join(FILES, "System-Navigation-Map.png"),
                    "<b>Navigation map</b> — the whole system on one page")]:
        if os.path.exists(f):
            r = send_file(chat, f, cap)
            out.append(("✔ sent: " if r.get("ok") else "✖ FAILED: ") + os.path.basename(f))
        else:
            out.append("✖ missing: " + os.path.basename(f))
    return ("📘 <b>Guide delivery</b>\n" + "\n".join(out) +
            "\n\n<b>Uniform access</b> — one way, home or away:\n" + TS + "/\n" +
            access_note())

def dispatch(chat, text):
    STATE["msgs"] += 1
    cmd, _, arg = text.strip().partition(" ")
    cmd = cmd.lower()
    if cmd == "/health": return cmd_health()
    if cmd == "/docker": return cmd_docker()
    if cmd == "/fan": return cmd_fan(arg.strip())
    if cmd == "/search": return cmd_search(arg.strip())
    if cmd == "/guide": return cmd_guide(chat)
    if cmd == "/status":
        return ("<pre>┌─🤖 TINYBOT STATUS ────────────\n"
                "│ chats served:  " + str(STATE["chats"]) + "\n│ msgs handled:  " + str(STATE["msgs"]) + "\n"
                "│ mode:          read-only + fan ctrl\n│ search:        on (DuckDuckGo)\n"
                "│ guide:         on (sends PDFs)\n└───────────────────────────────</pre>")
    if cmd in ("/chatid", "/myid"): return "Your chat ID: <code>" + chat + "</code>"
    if cmd == "/clear": return "Conversation reset."
    if cmd == "/start":
        return ("<pre>┌─🤖 HERMES GOVERNOR ───────────\n│ online · TinyBot v2.3\n└───────────────────────────────</pre>\n" +
                "<b>Uniform access</b> — one way, home or away:\n" + TS + "/\n" +
                access_note() + "\n/guide sends the connection PDFs. /help lists commands.")
    if cmd == "/help":
        return ("<pre>┌─🤖 COMMANDS ──────────────────\n"
                "│ /health   Pi summary + backup age\n│ /docker   containers, ports, URLs\n"
                "│ /fan      fan status + control\n│ /search q web search (DuckDuckGo)\n"
                "│ /guide    send connection PDFs\n│ /status   bot status\n"
                "│ /chatid   your chat ID\n│ /clear    reset\n│ /start    greeting\n"
                "└───────────────────────────────</pre>\n" +
                "<b>Uniform access</b>: " + TS + "/ — home or away.\n" +
                access_note())
    return "Unknown command. /help lists commands."

def handle(msg):
    chat = str(msg.get("chat", {}).get("id", ""))
    if ALLOWED and chat not in ALLOWED: return
    STATE["chats"] += 1
    text = (msg.get("text") or "").strip()
    if text: send(chat, dispatch(chat, text))

def sync_commands():
    cmds = [
        {"command": "health", "description": "📊 Pi health summary"},
        {"command": "docker", "description": "🐳 Containers: ports + URLs"},
        {"command": "fan", "description": "🌡️ Fan status + control"},
        {"command": "search", "description": "🔎 Web search"},
        {"command": "guide", "description": "📘 Send connection PDFs"},
        {"command": "status", "description": "🤖 Bot status"},
        {"command": "chatid", "description": "🆔 Your chat ID"},
        {"command": "clear", "description": "↺ Reset conversation"},
        {"command": "start", "description": "👋 Greeting"},
        {"command": "help", "description": "❓ List commands"},
    ]
    try:
        r = api("setMyCommands", commands=json.dumps(cmds))
        return "command menu synced: " + str(r.get("ok"))
    except Exception as e:
        return "menu sync failed: " + str(e)[:80]

def main():
    if not TOKEN: raise SystemExit("TELEGRAM_BOT_TOKEN missing")
    print(sync_commands())
    offset = 0
    while True:
        try:
            d = api("getUpdates", offset=offset, timeout=30)
            for u in d.get("result", []):
                offset = u["update_id"] + 1
                if "message" in u:
                    try: handle(u["message"])
                    except Exception as e: log_error("handle", e)
        except Exception as e:
            log_error("poll", e)
            time.sleep(5)

if __name__ == "__main__":
    main()
