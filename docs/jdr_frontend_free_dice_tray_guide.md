# JDR frontend free dice tray guide

## Goal

Keep the player portal paper-first while preserving a real table feeling:

- players can toss public dice freely in the frontend,
- the toss is animated immediately,
- the toss does **not** count mechanically by default,
- a toss only becomes authoritative when it is bound to an already declared intent or to a GM roll request.

## Contract

The free dice tray is split into two layers:

1. **Frontend table gesture**
   - immediate
   - local
   - animated
   - allowed even without a reason

2. **Backend authoritative binding**
   - only when a reason exists
   - only for a matching formula / actor
   - stored on the canonical visible tray once accepted

## What the player sees

In `/table`, the player now has:

- the authoritative visible public tray,
- a lightweight free dice tray,
- pending public requests that can either:
  - use the last matching free toss, or
  - generate a fresh frontend toss and bind it immediately.

## Why this remains paper-first

The UI does not force a CRPG action menu.
Players can still:

- speak freely,
- declare intent freely,
- play with dice for table feel,
- and only the relevant tosses are consumed by the runtime.

## Limits

This pass does not try to synchronize every purely playful local toss across all clients.
The important rule is narrower:

- the toss that becomes bound is the one sent to the backend and rendered on the canonical public tray.
