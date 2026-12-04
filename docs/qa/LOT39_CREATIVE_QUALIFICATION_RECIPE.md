# Recette — Qualification créative réelle (préparation, sans exécution payante)

**Statut :** prêt à autoriser — **aucun appel payant lancé**.  
**Dépend de :** chaîne validée PR #41→#44 (après réception 39bis) + stack WorldForge WF1–WF6 (smoke simulé).  
**Pas de lot 40** tant que cette qualification n’a pas séparé besoins réels et envies.

### Smoke WorldForge (simulé, gratuit)

Bancs déterministes A–E via `build_wf6_bench` + comparaison masquée `compare_masked_benches`  
(`tests/test_wf6_hooks_qualification.py`). Amorces (`playHooks`) dérivées de faits acceptés, ignorables sans effacer le fait. **Ne remplace pas** la qualification créative payante ci-dessous.

## Objectif

Évaluer si Talevyr produit des **mondes originaux et habitables**, pas seulement des documents conformes au schéma.

## Trois créations indépendantes

| Monde | Cadre | Attentes |
|---|---|---|
| **A** | Fantastique | Organisations sociales originales, histoire longue, activités ordinaires, aventure ouverte |
| **B** | Contemporain réaliste | Institutions crédibles, relations personnelles, enquête ou conflit social |
| **C** | Civilisation non terrestre | Contraintes physiques particulières ; techno / orga **non** dérivées du médiéval par défaut |

Parcours : contrats existants (`world_prep_contract`, hiérarchie, géographie causale, sociétés causales, seal / campaign / scenario). Fournisseur simulé interdit pour la note créative finale — uniquement pour smoke technique préalable.

## Grille d’évaluation (par monde)

1. Cohérence géographie / milieux / déplacements  
2. Profondeur historique + traces visibles du passé  
3. Originalité et vraisemblance des institutions / cultures  
4. Diversité métiers, coutumes, activités  
5. Individualité PNJ (objectifs, connaissances)  
6. Scénario qui **exploite** le monde préparé  
7. Liberté pour initiatives imprévues  
8. Continuité après sauvegarde et changement de scénario  

**Comparaison masquée :** exporter trois dossiers avec noms propres remplacés par `W1/W2/W3`, puis détecter structures narratives répétitives (même arc « roi-guerre-crise », mêmes institutions calquées, mêmes hooks).

**Lecture qualitative :** un évaluateur indépendant (humain) lit le dossier GM + extraits joueur, sans accès aux prompts de génération.

## Budget proposé — autorisation requise avant tout appel

### Fournisseur et modèles (proposition)

| Rôle | Fournisseur | Modèle proposé | Notes |
|---|---|---|---|
| Foundry monde / institutions | OpenAI | `gpt-4.1` ou `gpt-4.1-mini` pour passes locales | Pas d’Anthropic/OpenAI réel tant que non autorisé |
| Critique créative | OpenAI | `gpt-4.1` | Une passe par monde |
| Smoke technique | `simulated_local_v1` | — | Gratuit, déjà en place |

Alternative documentée : Anthropic `claude-sonnet-4` pour critique uniquement — **choisir un seul stack** à l’autorisation.

### Plafonds par monde

| Étape | Max requêtes | Entrée max (tokens) | Sortie max (tokens) |
|---|---:|---:|---:|
| Intent / genre / contraintes | 2 | 4 000 | 2 000 |
| Structure globale + régions | 3 | 8 000 | 4 000 |
| Sociétés / pratiques / PNJ | 4 | 10 000 | 6 000 |
| Scénario branché monde | 2 | 8 000 | 4 000 |
| Critique créative | 1 | 12 000 | 3 000 |
| **Total / monde** | **≤ 12** | **≤ 42 000** | **≤ 19 000** |

| Agrégat 3 mondes | Plafond |
|---|---|
| Requêtes | ≤ 36 |
| Budget financier | **≤ 25 USD** (arrêt à 20 USD d’usage cumulé) |
| Durée calendaire | 1 session d’autorisation |

### Critères d’interruption

1. Budget ≥ 20 USD ou tokens projetés > plafond  
2. Même squelette narratif détecté sur 2 mondes (masquage) avant la 3ᵉ génération lourde  
3. Échec contrat (`world_prep` missing institutions/places) non réparable en 1 retry  
4. Fuite de clé / provider non listé  
5. Demande implicite de lot 40 fonctionnalités pendant la run

### Format des traces (à produire si autorisé)

```text
qa/runtime/creative_qual/<world_id>/
  00_budget_ledger.json      # requêtes, tokens, coût estimé
  01_prep_plan.json
  02_accepted_world.json     # fingerprint + seal
  03_causal_geography.json
  04_causal_societies.json
  05_scenario.json
  06_masked_export.json      # noms remplacés
  07_eval_scores.json        # grille 1–8 + notes
  08_independent_reader.md   # lecture humaine
  provider_raw/              # prompts + réponses (hors git si sensibles)
```

Résultat attendu agrégé : `docs/qa/CREATIVE_QUALIFICATION_REPORT.md` (GO / NO-GO lot 40, besoins réels listés).

## Smoke technique (autorisé maintenant)

Sans appel payant : `build_societies_bench` + hiérarchie + géographie sur trois graines distinctes ; vérifier empreintes et absence de templates roi/guerre. Ne remplace **pas** la qualification créative.

## Autorisation

Cocher et dater avant lancement réel :

- [ ] Fournisseur / modèles confirmés  
- [ ] Plafond 25 USD accepté  
- [ ] Interruption à 20 USD acceptée  
- [ ] Évaluateur indépendant désigné  
- [ ] Ordre d’exécution A → B → C (ou parallèle plafonné)

**Signature autorisation :** _…………………………_ **Date :** _…………_
