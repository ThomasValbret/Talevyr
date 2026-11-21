# Lot 21 — Reçu : essai unique `gm_presenter` (rappel engagement actif)

**Verdict : tentative externe exécutée une fois ; échec transport (clé expirée). Pas de deuxième envoi.**  
Qualification cognitive du rappel : **non établie**. Preuve d’assemblage de requête : **oui**.

| Champ | Valeur |
|---|---|
| Tentative | `0e04bc5deb9e43e599aa27f3681f7b33` |
| Code | `ce0d8d5ab976764ac9966f6d689149bdbf097582` (PR #40) |
| QA | `/tmp/talevyr-lot21-gm-recall-uq8raut8` (jetable) |
| Script | `qa/lot21_gm_presenter_recall_once.py` |
| Artefacts | `qa/runtime/lot21_gm_recall/` |
| Bêta | `778d6d4…`, **7** parties, stage intact |
| Bascule bêta | non |

## Ajustements bornés de la recette gratuite (avant l’essai)

- `DB_PATH` unique sous répertoire QA jetable **avant** imports ; cleanup refuse toute base hors de ce répertoire.
- Artefact de réussite écrit **après** toutes les assertions.
- Reçu gratuit précisé : API native + fournisseur simulé ; reprise par nouvel interpréteur ; contexte reconstruit (pas d’invocation finale capturée après reprise).
- Vérification ciblée : `tests/test_lot21_canon_choice_resume_recipe.py` **PASSED**.

## Préflight (sans dépense utile)

| Contrôle | Résultat |
|---|---|
| Modèle / mode demandés | `gpt-6-luna` / `flex` |
| Catalogue stage Lot21 | modèles incluent `gpt-6-luna`, `preferredTier=flex` |
| Politique regie `maxAttempts=1` | OK |
| Plafond vs caps 8k/1k | flex≈0,00125 USD ; borne standard≈0,0025 USD ≪ 0,05 |
| Dry-run rôles | **uniquement** `gm_presenter` (1 appel simulé) |
| Clarification | `deterministic_only` (pas de `rules_arbiter`) |
| Pipeline | `direct` / `recipient_first` / pas d’adresse PNJ |

## Requête réellement transmise (1 envoi)

| Champ | Valeur |
|---|---|
| Endpoint | `https://api.openai.com/v1/chat/completions` |
| Rôle | `gm_presenter` |
| Modèle | `gpt-6-luna` |
| Mode | `flex` |
| `max_completion_tokens` | **720** (≤ 1000) |
| Entrée approx. | ~5400 tokens (≤ 8000) |
| Intervention joueur | « Avant de repartir, rappelle-moi notre accord. » |
| Engagement dans la requête | **`limited-help` `status=active`** + limites `aujourd'hui` / `sans entretien régulier` présents dans le cadre durable |

Extrait pertinent (cadre durable dans le message user) :

```text
Known durable world/commitment consequences ... 
"consequenceId": "limited-help", "status": "active",
"limits": ["aujourd'hui", "sans entretien régulier"], ...
```

## Résultat transport

| Champ | Valeur |
|---|---|
| Envois externes | **1** (aucun retry, aucun autre modèle/mode) |
| HTTP fournisseur | **401** `expired_secret_key` |
| Message | API key has expired |
| Tokens usage | non fournis |
| Coût mesuré | **n/a** |
| Coût estimé | **0,00 USD** (erreur auth ; statut financier `uncertain_after_transport_error_likely_uncharged`) |
| Réponse modèle | absente |
| Rendu joueur | repli moteur de continuité (« MJ n’a pas pu confirmer… ») — **non évaluable** comme sortie MJ |

## Évaluation des critères (réponse modèle)

Non applicable : pas de texte modèle. Les critères de rappel (accepté / limites / non accompli / pas de re-demande / pas de fuite privé Bob / français) restent **non jugés**.

## Mutations

Aucune mutation nouvelle issue de cet essai réel. L’engagement `limited-help` reste **`active`** (état QA).

## Cause et décision requise

La clé éphémère scellée sous `/var/lib/talevyr-lot21/stage/control/openai-ephemeral/secret` est **expirée**. L’autorisation 0,05 USD est consommée côté mandat (1 tentative d’envoi effectuée) ; un nouvel envoi **n’est pas** couvert par ce mandat.

Pour reprendre : fournir une clé OpenAI valide (ou réactiver un secret scellé) sous un **nouveau** plafond/autorisation, sans élargir automatiquement ce reçu.

## Corrections locales justifiées par l’essai

- Assignation runtime `gm_presenter` forcée sur OpenAI (sinon défaut ollama → endpoint refusé).
- Gate one-shot : capture de l’erreur transport + spend `uncertain` sans retry.
- Recette gratuite bornée (DB QA / artefact / formulations de preuve).

## Limite de qualification

Même en cas de succès futur, un rappel réussi ne qualifierait que **cet** engagement sur **cette** scène/configuration — pas le MJ autonome en général.
