# Lot 21 — Reçu : recette canon → choix joueur → conséquences → reprise

**Verdict : séquence gratuite démontrée de bout en bout. Lot clôturé pour cette portée gratuite.**  
Aucune bascule bêta. Aucun appel fournisseur externe dans la recette gratuite.

| Champ | Valeur |
|---|---|
| Exécuté (UTC) | 2026-11-21 |
| Tête de recette | `ce0d8d5ab976764ac9966f6d689149bdbf097582` |
| Candidat servi (bêta, non modifié) | `778d6d431f412b1c7b293e63694c1c644a022864` |
| Environnement | répertoire QA jetable unique (`DB_PATH` sous ce répertoire uniquement) |
| Preuve automatisée | `tests/test_lot21_canon_choice_resume_recipe.py` |
| Artefact JSON | `qa/runtime/lot21_recipe/lot21_canon_choice_resume_last.json` (écrit **après** toutes les assertions) |
| Parties bêta | **7** (inchangé) |
| Stage `fd2f0cda-b251-4efe-bddf-b6bef2307e02` | non touché |
| Appels payants (recette gratuite) | **0** |

## Nature exacte de la preuve gratuite

1. **Recette de l’API native du moteur avec fournisseur simulé** — `POST …/action` et lectures joueur réelles ; `call_chat_provider` monkeypatché pour l’acceptation.
2. **Reprise par nouvel interpréteur** chargeant la **même base** (`subprocess` + même `DB_PATH`), pas un rechargement de page.
3. **Composants de contexte reconstruits** après chargement à froid (`_durable_world_prompt_frame`, `_llm_user_prompt`, `build_role_context`) — **sans** capture préalable d’une invocation fournisseur finale après reprise.

## Différences pertinentes vs candidat servi

Le code exercé est la branche PR #40 au-dessus de `5fa62066…` / `778d6d4…`. Aucune bascule bêta.

## État initial (préparation opérateur documentée)

| Fait | Portée | Contenu |
|---|---|---|
| `aster-paraph` | privé Alice | paraphe d’Aster faux |
| `parcel-lease` | privé Bob | parcelle déjà louée |
| `archive-door` | partagé | porte des archives `ajar` |
| `limited-help` | partagé, **`offered`** | aide ponctuelle Alice → PNJ |

## Action joueur (chemin réel)

```
POST /api/play/sessions/{sid}/action
texte: J'accepte : je peux aider aujourd'hui, sans prendre en charge un entretien régulier.
```

Fournisseur simulé pour l’acceptation. Contrôles métier, identité, persistance et idempotence restent réels.

## Conséquence / reprise / contexte

- `limited-help` : **`offered` → `active`** (pas `fulfilled`) ; filtrage A/B ; croisé **403** ; rejeu commande sans double effet.
- Cold load : statut et compte d’événements commitment conservés.
- Cadre assemblé reconstruit : statut `active` + limites présents.

## Passage LLM réel

Exécuté une fois sous plafond 0,05 USD — **401 `expired_secret_key`**, aucun retry.  
Voir `docs/qa/LOT21_GM_PRESENTER_RECALL_ONCE_RECEIPT.md`.

## Clôture portée gratuite

Recette gratuite A→E (+ reconstruction contexte) satisfaite. Pas de publication bêta.
