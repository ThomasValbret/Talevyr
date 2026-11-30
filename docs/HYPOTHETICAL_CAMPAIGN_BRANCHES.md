# Branches hypothétiques sur les règles de campagne (DEM-10)

## Intention

Adapter l’idée prospective M17 (`simulateTrajectory` / `evaluateTrajectory`, lab EXP-004) à Talevyr — **sans** porter le calculateur hybride World+RNN (celui-ci reste dans CognitiveLab).

## Contrat

| Exigence | Comportement |
| --- | --- |
| Deux branches | `lawful_pressure` (acceptée) et `canon_rewrite` (rejetée) |
| Invariant rejeté | `sealed_world_baseline_immutable` |
| État canonique | empreinte SHA-256 inchangée sur la tranche `campaignFrame` / `content` / `ruleSystem` / `canonicalTimeline` / `canonicalFacts` / `worldPrep` |
| Sandbox | aucune écriture dans les clés canoniques pendant la simulation |
| Pas de LLM | évaluation déterministe bornée |

## Module

`branch_demo/hypothetical_campaign_branches.py`

- `run_two_branch_campaign_scenario(state)` — témoin structuré
- `attach_hypothetical_preview(state)` — attache uniquement `state['hypotheticalBranches']`

## Provenance

- Source lecture seule : `nimagent_origine@1140710` — `m17_world_state.nim`, `lab/EXP-004.md`, `lab/exp004/m17_prospective_lab.nim`
- Propriétaire du calcul historique M17 : CognitiveLab

## Témoin

```bash
python -m pytest tests/test_dem10_hypothetical_campaign_branches.py -v
```
