# Lot37 — Reçu : génération mondiale hiérarchique

**Branche :** `feature/lot37-hierarchical-world`  
**Base d’intégration Phase A :** `121e309` (PR #41 candidat)  
**Aucun appel payant. Aucun déploiement. Pas de fusion automatique.**

## Livrables

| Artefact | Chemin |
|---|---|
| Module | `branch_demo/world_hierarchy.py` |
| Inventaire | `docs/qa/LOT37_HIERARCHICAL_WORLD_INVENTORY.md` |
| Schéma | `docs/qa/LOT37_WORLD_HIERARCHY_SCHEMA.md` |
| Exemple | `docs/qa/LOT37_EXAMPLE_WORLD_HIERARCHY.json` |
| Tests | `tests/test_lot37_hierarchical_world.py` |
| Sortie brute pytest | `qa/runtime/v282/lot37_pytest.txt` |
| Preuve sérialisation / reprise | `qa/runtime/v282/lot37_serialization_resume.json` |

## SHA

| Rôle | SHA |
|---|---|
| Base (décision PR #41) | `121e309f25e5e9697ba2944a22e4631dfe130f07` |
| SHA exécuté / candidat lot37 | `02f50a4ae0bbcdb687c5e8f7c6c08f8cd0dd118f` |

## Ce qui est réutilisé

Contrats places / routes / milieu / inhabited / playable, `stable_id`, sceau `reusableWorld`, empreinte, overlays campagne, pas de second moteur.

## Recette comparative (3 cadres)

1. `fantasy_linked_settlements` — plusieurs établissements reliés  
2. `contemporary_metropolis` — quartiers urbains  
3. `orbital_habitat_cluster` — volumes aux physiques / accès distincts  

Pour chacun : structure globale → 2 lieux détaillés → relations → 3ᵉ à la demande → retour au 1ᵉr après sceau → consultation MJ.  
Comparaison à noms masqués via `organization_signature`.  
Tests : contrainte physique/sociale changée (ids/graines stables) ; renommage cosmétique seul.

## Résultats bruts

```text
pytest tests/test_lot37_hierarchical_world.py tests/test_integration_41_seal_resume.py -q
# 9 passed

pytest tests/test_lot35_practice_resource_circuit.py tests/test_lot36_milieu_from_facts.py -q
# 18 passed
```

Voir aussi `qa/runtime/v282/lot37_pytest.txt`.

## Limites rencontrées

- Les générateurs flat (`COMPLEXITY_BLUEPRINTS`, playable 2 lieux) restent des plafonds de préparation locale ; la hiérarchie synthétise des feuilles manquantes pour exprimer l’organisation sans prétendre peupler tout le représentable.
- L’expansion `playable_detail` s’appuie sur faits lieu / inhabited déjà présents ; elle ne lance pas encore des générateurs géographiques/historiques/sociaux spécialisés (piste suivante).
- Genre banc « métropole » : `realistic` (pas un genre `modern` dédié).

## Suite proposée (hors merge)

Intégrer progressivement des générateurs géographiques, historiques et sociaux spécialisés, en priorité sur les dépendances qui changent les actions des joueurs (accès, ressources, autorités, connaissances).
