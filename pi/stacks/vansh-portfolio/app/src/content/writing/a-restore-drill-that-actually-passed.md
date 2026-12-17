---
title: "A restore drill that actually passed"
date: "2026-12-18"
description: "A nightly backup is a promise. Restoring to scratch and matching the checksum is what makes it true."
tags: ["backups", "restic", "recovery"]
---

Backups do not exist until you have restored one. So I stopped trusting the green tick in the log
and ran a real drill.

## The drill

- Took a nightly NAS snapshot and restored it into a scratch location.
- Compared SHA-256 hashes: the restored data matched the source exactly.
- Removed the scratch copy only after the comparison passed.

## The boring part that mattered most

I capped the off-site copy to the data that would actually hurt to lose. Machine backups were
excluded because they blow through the free tier. Retention is seven daily, four weekly and six
monthly snapshots. The result is about 156 MB — small enough that the job keeps running without
me watching the bill.

**Lesson:** a capped backup that runs every night beats a perfect backup that gets disabled in a month.
