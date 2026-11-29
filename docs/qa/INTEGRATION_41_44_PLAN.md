# Plan d’intégration — PR #41 → #44 (sans fusion automatique)

**Date de constat :** 2026-11-28  
**Aucune fusion automatique. Aucun déploiement. Pas de lot 40 avant qualification créative.**

## État distant observé

| PR | Titre | Base | Tête | CI checks | État |
|---|---|---|---|---|---|
| #41 | Lots 22–36 world prep | `main` | `121e309` | aucun rollup visible | OPEN |
| #42 | Lot37 hiérarchie | `feature/world-prep-priority-chain` (#41) | `1f328a8` | aucun | OPEN |
| #43 | Lot38 / 38bis géographie | `feature/lot37-hierarchical-world` (#42) | `78feb07` | aucun | OPEN |
| #44 | Lot39 / 39bis sociétés | `feature/lot38-causal-geography` (#43) | *(après push 39bis)* | aucun | OPEN |

Chaîne empilée : **main ← #41 ← #42 ← #43 ← #44**.

## Migrations / données historiques

| Sujet | Risque | Mitigation |
|---|---|---|
| `campaignContinuity.populationOverlays` | Nouveaux sous-docs (`causalGeography`, `causalSocieties`) | Lecture tolérante `setdefault` ; absents = pas d’overlay |
| `knowledgeByActor` dict → list | Anciennes saves lot39 pré-39bis | Migration à la volée dans `_campaign_societies_overlay` |
| `cause.verifiable` | Alias déprécié | Toujours dérivé de `verificationStatus` |
| `historicalJournal` | Ne jamais tronquer | Déjà garanti 38bis/39bis ; tests reprise |
| Empreinte `world_content_fingerprint` | Inclut hierarchy / geo / societies baseline | Seal avant play ; événements hors empreinte |
| SQLite / regie | Pas de migration schéma SQL dédiée lots 37–39 | Vérifier saves JSON campagne uniquement |

**Sauvegardes :** conserver copies des `campaignContinuity` avant merge ; rejouer tests seal-resume + lot38 + lot39bis sur un dump réel anonymisé si disponible.

## Ordre de fusion proposé (manuel)

1. **CI verte** sur chaque PR (ajouter workflow si rollup vide — bloquant avant merge).  
2. **Revue humaine** reçus : `INTEGRATION_41_MERGE_DECISION`, `LOT37_*`, `LOT38BIS_*`, `LOT39BIS_*`.  
3. Merge **#41 → main** (squash ou merge commit selon convention dépôt) — *après* accord.  
4. Rebase / update **#42** sur nouveau main ; CI ; merge.  
5. Idem **#43**, puis **#44**.  
6. Tag `world-prep-chain-v1` sur main après #44.  
7. Smoke post-merge : seal-resume, lot37, lot38bis, lot39bis (simulated).  
8. **Qualification créative** (`LOT39_CREATIVE_QUALIFICATION_RECIPE.md`) — autorisation budget obligatoire.  
9. Seulement ensuite : décisions lot 40 (besoins issus du rapport créatif).

## Critères GO merge (par PR)

- [ ] SHA tête = SHA reçu  
- [ ] Tests ciblés + régression chaîne passent en CI  
- [ ] Pas de perte journal / fingerprint drift non documenté  
- [ ] Docs reçu à jour  
- [ ] Approbation explicite mainteneur (pas de bot merge)

## NO-GO

- Merge automatique Dependabot/queue sur cette chaîne  
- Déploiement prod  
- Ouverture lot 40 « parce que la stack existe »  
- Appels payants pendant l’intégration

## Résidu CI

Les `statusCheckRollup` GitHub sont vides sur #41–#44 au moment du constat. **Action :** brancher ou réactiver les checks pytest lots 35–39 sur les branches empilées avant toute fusion manuelle.
