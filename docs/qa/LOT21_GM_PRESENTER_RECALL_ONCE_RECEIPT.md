# Lot 21 — Reçu : essai(s) `gm_presenter` (rappel engagement actif)

**Verdict : clé Talevyr locale authentifiée ; Flex indisponible (429). Qualification cognitive non établie.**  
Assemblage de requête : **OK**. Aucun retry, aucune bascule de mode. Bêta non touchée.

| Champ | Valeur |
|---|---|
| Code | branche PR #40 (`a4bef49…` + ce commit) |
| Script | `qa/lot21_gm_presenter_recall_once.py` |
| Artefacts | `qa/runtime/lot21_gm_recall/` |
| Bêta | `778d6d4…`, **7** parties, stage intact |

## Ajustements bornés de la recette gratuite

- `DB_PATH` QA jetable avant imports ; cleanup borné ; artefact après assertions.
- Preuve gratuite : API native + simu ; cold interpreter ; contexte reconstruit.
- Test : `tests/test_lot21_canon_choice_resume_recipe.py` **PASSED**.

## Préflight commun

| Contrôle | Résultat |
|---|---|
| Modèle / mode | `gpt-6-luna` / `flex` |
| `maxAttempts=1` | OK |
| Plafond 0,05 vs caps | compatible |
| Dry-run | uniquement `gm_presenter` |
| Clarification | `deterministic_only` |

## Historique des envois

### A — secret stage Lot21 (expiré)

- Attempt `0e04bc5…` → **401** `expired_secret_key`

### B — `/opt/.keys` (copie encore expirée)

- Attempt `8ed13a4…` → **401** (fichier alors identique au secret stage)

### C — `/opt/.keys` renouvelée (attachée Talevyr) — **courante**

| Champ | Valeur |
|---|---|
| AttemptId | `85e1d4c428714c6585501bf6938f5853` |
| Secret | `/opt/.keys` (empreinte distincte de l’ancienne) |
| Envois | **1** |
| Modèle / mode demandés | `gpt-6-luna` / `flex` |
| Tokens demandés | ~5400 in / 720 out (dans les caps) |
| Requête | `limited-help` **`active`** + limites `aujourd'hui` / `sans entretien régulier` |
| Résultat transport | **429** `flex_unavailable` (`resource_unavailable`) |
| Coût | mesuré n/a ; estimé **0,00** ; `uncertain_after_transport_error` |
| Réponse modèle | absente |
| Rendu joueur | repli continuité moteur — non évaluable |
| Retry / bascule `default` | **non** (interdit par le mandat sans nouvel OK) |

Extrait requête (cadre durable) :

```text
"consequenceId": "limited-help", "status": "active",
"limits": ["aujourd'hui", "sans entretien régulier"]
```

## Évaluation cognitive

Non applicable (pas de texte modèle).

## Décision requise pour poursuivre

La clé est valide. Flex n’a pas de capacité au moment de l’essai. Options (chacune exige un **nouvel** OK explicite) :

1. Réessayer plus tard en **flex** (nouvel envoi autorisé).
2. Autoriser explicitement un envoi en `service_tier=default` (changement de mode).

Sans cela : pas de nouvel envoi.
