# Lot31 — Rencontre libre + séparation monde / campagne / scénario

**Branche :** `feature/world-prep-priority-chain` (PR #41)  
**Base examinée :** `33d65f5` (tête distante inchangée avant ce commit)  
**Aucun appel payant. Aucun déploiement. Aucun quota de PNJ.**

## Défauts de choix de personne (reproduits sur 33d65f5)

| Cas | Avant | Après |
|---|---|---|
| Quartier peuplé sans fiche locale | Emprunt d’une personne d’un autre quartier (`placeId` étranger) | Individualisation locale (`individualizedFromAggregate`, même `placeId`) |
| Lieu vide / désert | Renvoie une personne d’ailleurs ; le lieu seul réutilisait le dernier interlocuteur | `outcome=absent` ; `lookup(..., place_id=)` seul → `None` |
| Région sans fiches | `WorldNameLedger.assign` → `AttributeError` | `WorldNameLedger.name` ; écriture dans `campaignContinuity` |

Préparation : magnitudes stables sous bio/réordonnancement ; `bind_situation_cast` dérive les contacts des lieux/usages (un service peut manquer ; double fonction possible).

## Séparation observable des opérations

| Opération | Écrit | Ne touche pas |
|---|---|---|
| **Créer un monde** | `worldPrep.reusableWorld` + `worldVersionId` / fingerprint | campagne, scénario |
| **Créer une campagne** (ou save autonome) | `campaignContinuity` (`sourceWorldVersionId`, overlays, promesses) | `reusableWorld` |
| **Préparer un scénario** | `worldPrep.acceptedScenario` (+ historique `prepared`, `eventsFired=false`) | overlays de jeu, monde scellé |
| **Acte de jeu** | `campaignContinuity.populationContinuity` / `populationOverlays` | monde réutilisable |

Le scénario suivant d’une campagne relit via `effective_world_document` = `reusableWorld` + overlays campagne.  
Abandon/régénération de scénario : `abandon_scenario_prep` → aucun événement déclenché.

Parcours autonome : `campaignContinuity.mode=autonomous_scenario` (même continuité, sans produit campagne-studio).

## Épreuve A / B / autonome

Une seule version de monde (`worldVersionId` + fingerprint).  
- **Campagne A** : rencontre + promesse privée → après reprise, autre scénario : même personne se souvient (`promises`, `executed=false`).  
- **Campagne B** : même monde, pas de promesse.  
- **Autonome** : point de départ du monde.  
- Fingerprint `reusableWorld` **identique** avant/après.

## Recette publique (interfaces de jeu)

Bootstrap → tick de préparation → materialize monde/scénario → lobby → `/action`.  
Fournisseur **sim** uniquement (réponse/intention depuis le contexte).  
Le moteur établit les identités et conserve les effets.  
Frontière de simulation : `call_chat_provider` / `_call_chat_provider_with_budget` monkeypatchés → `sim-lot31` ; pas d’API payante.

### Déclarations PJ et sorties brutes

Voir `qa/runtime/v282/lot31_player_excerpts.json`.

**Branche engagement — premier état qui diverge :** promesse enregistrée (`executed=false`).  
**Branche abstention — premier état qui diverge :** `refusals` sans `promises`.  
**Conséquence perceptible :** pratique des créneaux écrite dans `campaignContinuity.populationOverlays.practiceShifts` ; un tiers peut en subir l’effet (`knowsPrivateConversation=false`) sans connaître l’échange privé.

Circulation des faits : `qa/runtime/v282/lot31_circulation.json`.

## Commandes

```bash
PYTHONPATH=. /opt/talevyr-beta-env/bin/python -m pytest \
  tests/test_lot29_inhabited_region_population.py \
  tests/test_lot30_population_play_circuit.py \
  tests/test_lot31_seek_contact_and_layers.py -q
# 21 passed
```

## Fichiers principaux

- `branch_demo/world_campaign_layers.py` — couches + circulation  
- `branch_demo/inhabited_region.py` — choix de personne, actes PJ  
- `branch_demo/ordinary_npc.py` — plus d’emprunt par lieu seul ; pas d’écriture dans le monde scellé  
- `branch_demo/world_prep_contract.py` — sceau à l’acceptation ; scénario sur monde effectif  
- `branch_demo/engine.py` — actes population avant jet ; save garde `sourceWorldVersionId`  
- `tests/test_lot31_seek_contact_and_layers.py`
