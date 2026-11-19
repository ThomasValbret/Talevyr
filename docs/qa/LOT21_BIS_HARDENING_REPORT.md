# Lot 21 bis — Correction d’autorité, continuité et orchestration

**Branche :** `codex/lot21-multi-role-architecture`  
**Base de travail :** PR #35 (non fusionnée)  
**Bêta publique :** non modifiée  
**Fusion :** non

## Synthèse

Les correctifs rendent le lot 21 **utilisable et sûr** sans ajouter de nouvelles capacités marketing. La passe OpenAI réelle (16 contributions, 11 appels payants, ≈0,005729 USD) reste la référence de qualification narrative ; cette passe bis corrige les frontières d’autorité et instrumente les chemins de jeu pour une nouvelle qualification API limitée.

## Défauts réellement corrigés

| ID | Défaut | Correction |
|---|---|---|
| P0-cockpit | `ordinary_npc` / `deepen_npc` mutaient le canon via `generate` | `generate` = proposition seule ; `accept` / `npc/create` pour mutations explicites, persistées, idempotentes |
| P0-scopes | `view:canonical` / 403 passerelle | Scopes `command:gm_assist*` ; routes GM autorisées pour MJ/organisateur uniquement ; joueur ordinaire toujours refusé |
| P0-traces | `public_invocation_trace` exposé tel quel | Projections `player` / `human_gm` / `operator` ; `/view` reçoit la projection joueur |
| P0-continuité | Tours 5–7/11–16 : flex `429 resource_unavailable` → `uncertain` bloquant + contribution `done` avec texte minimum | Échecs définitifs → `failed_capacity` (libération) ; une reprise contrôlée flex→default si grant l’autorise ; worker → `needs_confirmation` si fault_containment |
| P1-multi | Tor silencieux malgré adresse collective | Budget multi-destinataires relevé si `multiRecipient` ; pas d’abort avant extras ; notice si extra échoue |
| P1-mémoire | `sources: ['actor.memory']` sans sélection | Sélection réelle temporal/relational/canonical (+ cluster si dispo) ; marqueur `actor.memory.empty` sinon |
| P1-identité | Ouverture « Mira » vs fiche Soren | Roster humain confirmé injecté dans l’ouverture ; sync nom déclaré depuis bio |
| P1-share | `pick_shared_financing` hors chemin | Choix share-pool dans `finance.validate` / `reserve` avant réservation |
| P1-critique | `creative_critique` déclaratif | Branche exécutable qui reçoit la proposition foundry et la révise |

## Défauts reproduits mais encore ouverts

- Indisponibilité flex intermittente côté fournisseur (externe) : atténuée, non éliminée.
- Qualité narrative post-correction **non rejouée** ici avec API (voir `LLM_NOT_TESTED` si clé absente / plafond).
- Promotion deep-sim ordinaire reste dépendante des seuils runtime existants.

## Fonctionnalités non accessibles

- Cockpit MJ via joueur ordinaire (intentionnel).
- Traces opérateurs complètes via `/view` joueur (intentionnel).

## Fonctionnalités seulement testées déterministiquement

- Séparation propose / accept / create NPC + idempotence.
- Projections d’audience des traces.
- Routage multi-destinataires (NL + budget speakers).
- Classification `failed_capacity` / outcome contribution.
- Présence de `creative_critique` dans le profil `rich` + branche code.
- Share-pool bind dans `validate` (sans dépense API).

## Fonctions observées avec API réelle (passe antérieure)

- Adresse NL mono-destinataire (Lyra, Aster, Tor solo, Marshal).
- Différenciation de rôles sur le même modèle.
- Prep riche (scenario / cast / opening) + `newNpcs` ordinaires.
- Coût ≈ 0,005729 USD / 11 appels.

## Risques de sécurité / confidentialité résiduels

- Un MJ habilité voit les prévisualisations de propositions ; les coûts des autres financeurs restent masqués sauf s’il est aussi propriétaire.
- Les traces opérateurs restent techniques : ne pas les exposer sur la passerelle joueur.
- La reprise flex→default consomme une seconde tentative autorisée : surveiller les grants qui n’incluent pas `default`.

## Comparaison tours 5–7 et 11–16

| Tour | Avant | Cause exacte | Après correctif (comportement attendu) |
|---|---|---|---|
| 5 | `done` + « MJ n’a pas pu confirmer » ; attempt `gm_presenter` `uncertain`/`held` | flex 429 resource_unavailable | attempt `failed_capacity` libéré ; éventuelle reprise `default` ; contribution `needs_confirmation` si toujours indisponible |
| 6–7 | idem, cascade sans nouvel appel utile | même 429 + réservation tenue | plus de blocage par `uncertain` définitif ; table peut réessayer |
| 11–16 | plusieurs `done` avec notices d’indisponibilité | mêmes 429 / dégradation | notices ≠ succès narratif ; statut contribution honnête |

**Ne pas compter 16 contributions admises comme 16 tours narratifs réussis.** Succès narratifs observés côté API : tours avec appels complétés (prep + 1–4, 8–10 notamment).

## Preuves droits cockpit

- Joueur : proxy refuse `/gm-assist*` (hors allowlist joueur).
- MJ/organisateur : allowlist GM + capability opérateur / scopes `command:gm_assist*`.
- `generate` n’appelle plus `spawn_ordinary_npc` / `promote_ordinary_if_needed`.
- Tests : `test_gm_assist_ordinary_npc_is_proposal_not_canon`.

## Preuves sélection financière

- `finance.validate` appelle `_pick_shared_financing_locked` avant réserve.
- `policies()` expose un modèle représentatif si seul le share-pool finance le rôle.
- Pas de bascule silencieuse mid-attempt (engage revalide le grant déjà choisi).

## LLM

Si aucune autorisation API valide n’est encore active pour cette passe bis : les validations cognitives restantes sont marquées **`LLM_NOT_TESTED`**. Les contrôles déterministes ci-dessus suffisent à rendre la PR révisable.
