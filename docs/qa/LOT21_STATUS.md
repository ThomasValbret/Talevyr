# Lot 21 — Statut

**Branche :** `codex/lot21-multi-role-architecture`  
**Base :** `main` @ `c3a88d78f9eee0d22d84f0c6bc8406b8d5382094`  
**Fusion main / déploiement bêta :** non (revue requise)

## Livré

### Lot A — Rôles & contextes
- `branch_demo/role_context.py` — contextes filtrés + sélection mémoire réelle
- `branch_demo/natural_address.py` — résolution NL des destinataires (+ multi)
- `branch_demo/invocation_trace.py` — traces inspectables **par audience**
- Conversation : adresse naturelle ; multi-destinataires avec budget speakers
- Tour GM : médiation PNJ conditionnelle ; prompt système par rôle
- Ouverture : roster humain confirmé (anti Mira/Soren)

### Lot B — Finance & cockpit
- Table `share_pools` + APIs shares (Config C)
- `pick_shared_financing` **branché** dans `finance.validate` / `reserve`
- Cockpit : `generate` (proposition) ≠ `accept` ≠ `npc/create` (ordre direct)
- Scopes `command:gm_assist*` ; passerelle bêta MJ/organisateur uniquement
- Reprise contrôlée flex→default sur 429 capacité ; `failed_capacity` libère la réserve

### Lot C — PNJ
- Densité = préférence deep-sim, pas plafond monde
- Roster ordinaire conservé au bootstrap
- `newNpcs` dans la branche cast fournisseur
- `ordinary_npc.py` — spawn / promotion progressive

### Lot D — Génération
- Profil `rich` : `world_foundry` + `creative_critique` **exécutable**
- Branche provider `_apply_provider_world_foundry_branch`
- Branche provider `_apply_provider_creative_critique_branch` (reçoit la proposition)

## Lot 21 bis
Voir `docs/qa/LOT21_BIS_HARDENING_REPORT.md`.

## Tests
`tests/test_lot21_role_contexts_and_address.py` — 10 passed

## Non engagé ici
- Fusion `main` / update bêta publique
- Nouvelle passe narrative API complète (plafond/autorisation distincts)

## Passe OpenAI réelle (autorisée, antérieure)

Voir `docs/qa/LOT21_REAL_OPENAI_REPORT.md` — 16 contributions admises, **pas** 16 tours narratifs réussis ; ≈0,0057 USD / 3,00.
