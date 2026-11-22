# Lot 21 — Prochain scénario court MJ (préparation → exécuté)

**Statut :** **exécuté et clôturé** (recette gratuite). Voir `LOT21_CANON_CHOICE_RESUME_RECEIPT.md`.  
**Contexte :** correctif d’attestation clôturé en bêta (`778d6d4…`). Recette sur instance QA isolée ; bêta non rebasculée.

## Défauts encore ouverts (dépôt) — statut après recette

1. **Cohérence du canon** — exercée sur offered→active + refus fulfilled sans preuve : OK sur cette scène.
2. **Conséquences des choix** — action joueur réelle → trace durable + filtrage A/B : **démontré**.
3. **Reprise** — cold load processus sur même DB : **démontré**, sans doublon (idempotence commande).

## Scénario court (exécuté)

Espace / partie **QA synthétique** dédiée (pas les parties historiques personnelles).

| Étape | Résultat |
|---|---|
| A. État initial figé | Opérateur : privés A/B + porte partagée + engagement `offered` |
| B. Lecture joueur | `/canonical-consequences` acteur-lié ; croisé → 403 |
| C. Choix explicite | `POST …/action` Alice (fournisseur simulé documenté) |
| D. Canon après choix | `limited-help` → `active` ; pas de fuite privé ; historique append-only |
| E. Reprise | Sous-processus froid / même `DB_PATH` → même canon |
| F. MJ (assemblage) | Cadre durable + prompt user + `gm_presenter` context : statut `active` présent |
| G. MJ cognitif payant | **succès `default`** sur rappel `limited-help` actif ; voir `LOT21_GM_PRESENTER_RECALL_ONCE_RECEIPT.md` |

## Hors périmètre (toujours)

- Appels `gm_presenter` payants / Flex / nouveau financement (sans autorisation)
- Requalification des two attempts `uncertain` historiques
- Modification des sept parties de production / bascule bêta

## Critère de réussite

Satisfait pour la recette gratuite. Le passage LLM réel unique reste une admission distincte (plafond proposé dans le reçu).
