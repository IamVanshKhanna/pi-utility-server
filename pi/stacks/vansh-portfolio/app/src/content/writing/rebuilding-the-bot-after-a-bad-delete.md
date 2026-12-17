---
title: "Rebuilding the bot after a bad delete"
date: "2026-12-18"
description: "A bad remove command killed the Telegram bot. The rebuild fixed the cause, not just the symptom."
tags: ["tinybot", "automation", "security"]
---

A mistyped remove command deleted the Telegram bot I use for quick Pi status checks. The obvious
fix was to redeploy it. The useful fix was to make the same mistake harmless next time.

## The rebuild

The bot is back at the exact path its service expects, enabled on boot and owned by a single chat ID.
It reports health, containers, fan presets, backup ages and search results in plain, framed text.
The popup command menu is generated from the same command list, so it cannot drift.

## Two bugs worth writing down

- An earlier version relayed secret values into messages. That path is gone: responses are built from
  fixed templates and never echo credentials. The leaked token was rotated first.
- The stopped-container section showed only names. It now shows when each container stopped and why —
  exit code, out-of-memory flag or error — as a numbered list.

## Making the mistake survivable

The source now lives inside the nightly NAS backup and the capped off-site backup. The same typo would
cost a restart, not a rewrite.

**Lesson:** if a single command can destroy something, put that something where the backups already are.
