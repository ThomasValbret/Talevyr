# Lot 21 — Reçu : essai(s) `gm_presenter` (rappel engagement actif)

**Verdict : assemblage de requête OK ; transport bloqué par clé OpenAI expirée. Qualification cognitive non établie.**  
Bêta non touchée.

| Champ | Valeur |
|---|---|
| Code | `81e6448…` (PR #40) |
| Script | `qa/lot21_gm_presenter_recall_once.py` |
| Artefacts | `qa/runtime/lot21_gm_recall/` |
| Bêta | `778d6d4…`, **7** parties, stage intact |
| Bascule bêta | non |

## Ajustements bornés de la recette gratuite

- `DB_PATH` unique sous répertoire QA jetable **avant** imports ; cleanup refuse toute base hors de ce répertoire.
- Artefact de réussite écrit **après** toutes les assertions.
- Reçu gratuit précisé : API native + fournisseur simulé ; reprise par nouvel interpréteur ; contexte reconstruit.
- Vérification : `tests/test_lot21_canon_choice_resume_recipe.py` **PASSED**.

## Préflight commun

| Contrôle | Résultat |
|---|---|
| Modèle / mode | `gpt-6-luna` / `flex` |
| Politique `maxAttempts=1` | OK |
| Plafond 0,05 vs caps 8k/1k | compatible (flex≈0,00125) |
| Dry-run rôles | uniquement `gm_presenter` |
| Clarification | `deterministic_only` |
| Pipeline | `direct` / `recipient_first` / sans adresse PNJ |

## Tentative A — secret stage Lot21

| Champ | Valeur |
|---|---|
| AttemptId | `0e04bc5deb9e43e599aa27f3681f7b33` |
| Secret | `/var/lib/talevyr-lot21/stage/control/openai-ephemeral/secret` |
| Envois | 1 |
| Requête | `limited-help` **active** + limites présents |
| Résultat | **401** `expired_secret_key` |
| Retry | non |

## Tentative B — `/opt/.keys` (demande opérateur)

| Champ | Valeur |
|---|---|
| AttemptId | `8ed13a4d9f4845ed99b1215266d3cb07` |
| Secret | `/opt/.keys` |
| Identité du secret | **identique octet à octet** au secret stage Lot21 (même empreinte) |
| Envois | 1 |
| Requête | à nouveau `limited-help` **active** + limites |
| `max_completion_tokens` | 720 (≤1000) ; entrée ~5400 (≤8000) |
| Résultat | **401** `expired_secret_key` (identique) |
| Coût mesuré | n/a ; estimé **0,00** ; statut `uncertain_after_transport_error` |
| Réponse modèle | absente |
| Rendu joueur | repli continuité moteur — non évaluable |
| Retry | non |

## Preuve d’assemblage (inchangée)

Le message user transmis contient le cadre durable :

```text
"consequenceId": "limited-help", "status": "active",
"limits": ["aujourd'hui", "sans entretien régulier"]
```

## Évaluation cognitive

Non applicable (pas de texte modèle). Critères de rappel non jugés.

## Blocage restant

OpenAI refuse la seule clé locale disponible (`/opt/.keys` = secret Lot21 expiré).  
Il faut une **nouvelle** clé OpenAI valide (distincte) + autorisation d’un nouvel envoi. Aucun autre `sk-` distinct trouvé sous `/opt`.

## Corrections locales

- Script : secret via `TALEVYR_OPENAI_SECRET_FILE` / `/opt/.keys` en priorité.
- Assignation runtime `gm_presenter` → OpenAI.
- Gate one-shot + capture d’erreur transport sans retry.
