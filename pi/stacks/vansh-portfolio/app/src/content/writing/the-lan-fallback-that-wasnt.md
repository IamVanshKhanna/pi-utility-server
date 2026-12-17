---
title: "The LAN fallback that wasn't"
date: "2026-12-18"
description: "I told people they could open the dashboard on the home LAN. A curl from my laptop returned 000. Here is what actually blocked it."
tags: ["networking", "tailscale", "honesty"]
---

The Telegram bot used to say that any device on home Wi-Fi could open the dashboard at the
Pi's LAN address. It was a neat idea. It was also wrong.

## The test

From a second laptop on the same network:

`curl http://192.168.68.63` returned **000** — not a 403, not a 404. Nothing was listening.

## Why it could never have worked

Two independent reasons:

- The firewall denies incoming traffic by default and only allows SSH and Samba from the LAN subnet.
- The reverse proxy binds loopback and Tailscale Serve listens on the tailnet interface only.
  There is no LAN HTTP listener at all.

## What changed

The bot and the runbook now say one thing: install Tailscale, open the hostname. The LAN address
is labelled SSH/Samba only, and the bold formatting applies to the label rather than the sentence.

**Lesson:** an untested fallback is not a fallback. Measure it first, then write the documentation.
