---
title: "A container pinned to a stale address"
date: "2026-12-18"
description: "The password vault would not start because its port was bound to an old tailnet IP. Bind loopback, let the overlay expose it."
tags: ["docker", "networking", "postmortem"]
---

The password vault had been stuck in `created` state for months. Docker reported error 128:
it could not bind a host port to an old tailnet address that no longer belonged to the machine.

## The fix

- Backed up the compose file first.
- Changed the binding from the stale address to loopback on the same internal port.
- Recreated just that container. Its data volume was untouched, so nothing in the vault changed.
- Added a Tailscale Serve route and verified it from a second machine over HTTPS.

## Why loopback is the right default

Binding directly to a tailnet IP couples the container to whatever address happens to be assigned
that week. Binding to loopback and letting the overlay handle exposure survives IP changes, keeps
the service off the LAN, and makes the access path the same at home and away.

**Lesson:** own the address at the overlay layer, not in the container definition.
