# Lot34 — Pratique jouable, état de campagne, A→A2

**Branche :** `feature/world-prep-priority-chain` (PR #41)  
**Tête revue précédente :** `4270e13`  
**Aucun appel payant. Aucun déploiement.**

## Reçu court

| | |
|---|---|
| **Fait initial (monde)** | Allocation locale : la commune des jardins alloue l’eau et les tours de culture (`hierarchical_institution`, dépendance `allocate`). |
| **Acte qui fait évoluer A** | « Je demande que [pratique] passe en liste ouverte… » auprès du décideur → `practice_changed` ; effet public : *La liste des passages devient consultable sans passe-droit.* |
| **Second joueur** | Même démarche après abstention → `no_commitment` ; après changement → lit l’état courant (`practice_changed` / modalité déjà ouverte). Confidence siège1 seulement. |
| **Dans A2** | Save A → load-slot → `POST …/campaign/next-scenario` ; PNJ reparle ; même démarche retrouve l’état changé. B + aventure autonome (même version) retrouvent la situation initiale. |

Preuves : `qa/runtime/v282/lot34_player_excerpts.json`, `lot34_circulation.json`.

## Monde

`_build_ordinary_practices` part des dépendances lieu × personnes × ressource (faits auteur / fonderie), pas de trois couples fixes. Régimes `family` / `hierarchical_institution` / `informal_community` selon les faits. Sans institution : ressource encore en jeu, personne ne tranche seul (`implicationIfNoInstitution`).

## Campagne

État courant partagé (`practiceStates`) relu par MJ / PNJ / règles. Distincts : changement, apprentissage témoin, confidence. Témoin à l’écart peut donner une info périmée.

## Réception

Échec publié seek sans nom → clarification « répéter » : contourné pour les actes population. Parcours public : seek → orientation → décideur, sans préassignation ni écriture directe dans la sauvegarde.

## Frontière de simulation

| Moteur | Fournisseur (sim) |
|---|---|
| Cible, savoir, autorité, écriture durable, état de pratique, next-scenario, texte public des actes population | Voix / reformulation sous la décision |
| Versionnement routes auteur + fingerprint monde | — |

## Régressions

```text
pytest tests/test_lot34_practice_campaign_play.py \
       tests/test_lot33_ordinary_practice_facts.py \
       tests/test_lot32_seek_arbitration_circuit.py \
       tests/test_lot31_seek_contact_and_layers.py -q
# 28 passed
```

## SHA testé

`dd7711836bf0019a075748d7c95a21dc216c79ec` (poussé sur PR #41).
