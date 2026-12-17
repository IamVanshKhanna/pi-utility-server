---
title: "Thirty containers to seventeen"
date: "2026-12-18"
description: "The most valuable infrastructure work I did this year was deleting things."
tags: ["homelab", "simplification", "decisions"]
---

At its peak the homelab ran thirty containers across two nodes. It now runs seventeen on one Pi.
Nothing important was lost. A lot of complexity was.

## What went

The self-hosted mesh coordinator stayed as a legacy container but stopped being the control plane;
Tailscale handles that now. A sprawling metrics stack collapsed into one small agent. Several
"useful later" services were deferred indefinitely — a log viewer, a portal redesign, hardware
upgrades — and the system got calmer immediately.

## What earned its place

A hardware watchdog, a web console for emergencies, a real restore drill, a small capped off-site
backup, and a Telegram bot that answers the questions I actually ask.

## The rule I kept

If a service has not been opened in a month and nothing depends on it, it is a candidate for removal.
Deferring a decision out loud is better than quietly maintaining something nobody uses.

**Lesson:** the senior move is often subtraction, and saying so out loud is part of the job.
