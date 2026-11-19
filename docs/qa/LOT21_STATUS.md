# Lot 21 — Statut

**Branche :** `codex/lot21-multi-role-architecture`  
**Base :** `main` @ `c3a88d78f9eee0d22d84f0c6bc8406b8d5382094`  
**Fusion main / déploiement bêta :** non (revue requise)

## Livré

### Lot A — Rôles & contextes
- `branch_demo/role_context.py` — contextes filtrés par rôle
- `branch_demo/natural_address.py` — résolution NL des destinataires (+ multi)
- `branch_demo/invocation_trace.py` — traces inspectables expurgées
- Conversation : adresse naturelle avant `recipient_first`
- Tour GM : médiation PNJ conditionnelle ; prompt système par rôle

### Lot B — Finance & cockpit
- Table `share_pools` + APIs shares (Config C)
- `pick_shared_financing` / `share_pool_map`
- `POST /sessions/{id}/gm-assist/generate` — propositions non canoniques
- Bundle assist enrichi (actions, traces, rôles déléguables)

### Lot C — PNJ
- Densité = préférence deep-sim, pas plafond monde
- Roster ordinaire conservé au bootstrap
- `newNpcs` dans la branche cast fournisseur
- `ordinary_npc.py` — spawn / promotion progressive

### Lot D — Génération
- Profil `rich` : tâches `world_foundry` (+ critique déclarée)
- Branche provider `_apply_provider_world_foundry_branch`
- Tentatives multi-slots préservées si explicitement configurées

## Tests
`tests/test_lot21_role_contexts_and_address.py` — 8 passed

## Non engagé ici
- Partie narrative API réelle 12–20 tours (plafond/autorisation explicites requis)
- Expériences A/B/C isolées avec vrai fournisseur
- Fusion `main` / update bêta publique

## Passe OpenAI réelle (autorisée)

Voir `docs/qa/LOT21_REAL_OPENAI_REPORT.md` — 16 tours, ≈0,0057 USD / 3,00.
