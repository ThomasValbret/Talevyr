# Lot 64 — mémoire longue et contexte par destinataire

Base: ed74105db5543138cde3fee75c3218e05665fc9e. No provider calls or production changes.

- Keep canonical events and actor event references durably; keep display/prompt windows bounded.
- Rank authorized event summaries and actor-known fact versions before the prompt cap, with recent fill.
- Keep source identity, learned/version sequence and evidence in the actual role-context formatting.
- A later confidential revision must not replace the version known by another actor.
- CI: regression over 1206 events, JSON round-trip, actor isolation, prompt evidence and diagnostic cap.

Limits: lexical relevance only for canonical events/facts; existing optional cluster retrieval is unchanged. No recovery of historical records already truncated by older releases. No historical as-of query or semantic benchmark; no local full suite or paid qualitative qualification.
