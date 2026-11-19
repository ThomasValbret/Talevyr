# Lot 21 — Matrice des court-circuits et correctifs

SHA de référence : `c3a88d78f9eee0d22d84f0c6bc8406b8d5382094`  
Branche : `codex/lot21-multi-role-architecture`

| Mécanisme | Présent ? | Raccordé ? | Chemin d’aujourd’hui | Défaut | Correction Lot21 |
|---|---|---|---|---|---|
| Un LLM / plusieurs contextes de rôles | Oui (`director_stack`, prompts dossier) | Partiel | Tour = surtout `gm_presenter` + prompt unique | Contextes non filtrés par rôle | `role_context.py` + prompts système par rôle + traces |
| Adresse naturelle / multi-destinataires | Partiel | Cassé hors UI | `recipient_first` exige `addressedToActorId` UI | Lot20 : noms dans le texte ignorés | `natural_address.py` avant le gating |
| Médiation GM des paroles PNJ | Oui | Trop stricte | Instruction fixe « mediated by GM » | Compagnons/PNJ ventriloqués | Conditionnelle à `npcSpeechThroughGM` / `router_if_room` |
| Financement collaboratif Config C | Connexions/grants/sélections | Sélection 1 grant/rôle | Config A/B seulement | Pas de pool partagé | `share_pools` + APIs shares + `pick_shared_financing` |
| Cockpit MJ humain | Bundle gm-assist | Diagnostic | Modes humains → relais texte sans délégation utile | Outils non actionnables | `POST …/gm-assist/generate` (proposition non canon) |
| Plafond PNJ 2/4/6 | `_build_npcs` density | Oui (trop) | Truncation bootstrap | Monde sous-peuplé | densités = préférence deep-sim ; roster ordinaire conservé ; `newNpcs` |
| PNJ ordinaires / promotion | `npc_runtime` | Partiel | Promotion existante, spawn minimal absent | Figurant = dossier complet | `ordinary_npc.py` + assist spawn/promote |
| Génération monde riche | Manifeste + studios | Templates + 3 appels | `world_foundry` jamais appelé | Structure décorative | branche `world_foundry` (profil rich) + tâches prep étendues |
| Traces d’invocation | Non | — | Faute / budget seulement | Impossible de prouver le rôle exécuté | `invocation_trace.py` |

## Lots livrés (vertical)

- **A** — routage d’adresses, contextes spécialisés, médiation conditionnelle, traces  
- **B** — share pools finance + cockpit generate  
- **C** — PNJ ordinaires, newNpcs, densité réinterprétée, promotion  
- **D** — world_foundry provider branch + profil rich adaptatif  

API réelle narrative : **non engagée** dans ce lot (autorisation/plafond requis séparément).
