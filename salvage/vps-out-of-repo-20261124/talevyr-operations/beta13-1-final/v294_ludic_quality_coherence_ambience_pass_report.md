# Passe v294 — Qualité ludique, cohérence et ambiance

Version cible : **Graphwrite-RPG 0.2.94**

## 1. Objectif

Conduire l'équivalent instrumenté d'une heure de jeu dans chacun des trois modes générés en v293, avec deux ou trois PJ IA, mesurer les défauts de rythme et de narration sur la durée, corriger le runtime au fur et à mesure, puis livrer les scripts et preuves de QA avec la version.

La passe ne devait pas augmenter le nombre normal d'appels IA. Elle devait améliorer ce que le MJ reçoit et la manière dont il utilise une préparation riche au fil des tours.

## 2. Baseline reproduite

Avant correction, les trois sessions de 20 tours présentaient un défaut commun :

| Mesure | Investigation | Fantasy | Cyberpunk |
|---|---:|---:|---:|
| cadre ludique live | 0/20 | 0/20 | 0/20 |
| ratio d'ouvertures uniques | 0,10 | 0,10 | 0,10 |
| ratio d'invitations uniques | 0,05 | 0,05 | 0,05 |
| `Que faites-vous ?` générique | 20 | 20 | 20 |
| canaux sensoriels utilisés | 2 | 2 | 2 |
| continuité canonique reprise publiquement | 0 | 0 | 0 |

Les scénarios étaient riches et les pistes étaient câblées, mais le provider littéral pouvait produire vingt variantes de la même structure de beat. Le problème était donc live : rythme, répétition, révélation, continuité et emploi équilibré des fronts.

## 3. Ajustements effectués pendant les playtests

### 3.1 Cadre ludique déterministe

Ajout de `branch_demo/ludic_quality.py`, sans appel de modèle supplémentaire.

Le cadre fournit au MJ : phase, canal sensoriel, motif, plafond de révélation, forme d'invitation, fait canonique pertinent, pulse de front, branche active et formulations récentes à éviter.

### 3.2 Révélation trop rapide

Une première implémentation engageait implicitement une piste à chaque action libre. Cela faisait progresser trop vite l'enquête. Le correctif distingue maintenant :

- piste montrée au MJ ;
- piste réellement engagée par une action pertinente ;
- piste/révélation devenue canonique.

Le passage à `converging` ne peut plus survenir avant le dixième beat et `earned_partial` avant le seizième, sauf révélation canonique explicite.

### 3.3 Monopolisation d'un front

Le premier playtest Fantasy utilisait le même front sur environ 61 % des beats. La sélection intègre maintenant une pénalité de récence/fréquence du front, tout en doublant le poids de la pertinence de l'action. Résultat final : domination maximale de 0,30 à 0,33 selon le mode.

### 3.4 Climax permanent

Le premier run Cyberpunk restait en phase `climax` pendant sept beats consécutifs dès que les horloges dépassaient 75 %. La correction conserve les pics mais intercale exploration, relation, pression et respiration. Le run final Cyberpunk contient trois climax, non consécutifs en boucle.

### 3.5 Continuité booléenne et successive

Le helper textuel transformait `False` en chaîne vide. Les cues affichaient donc `accessible:`. Il préserve maintenant explicitement `accessible:false` et `accessible:true`.

Chaque session injecte puis exploite deux transformations successives d'un même lieu. Les deux états apparaissent dans le cadre MJ et dans la narration publique.

### 3.6 Faux positifs de bifurcation

Une phrase comme « mettre l'explication à l'épreuve au lieu de la croire » pouvait être prise pour une bifurcation scénaristique. La détection exige désormais des verbes de changement de route/plan ou des formulations explicites.

### 3.7 Coût QA

Les campagnes longues ralentissaient fortement lorsque chaque artifact conservait les prompts complets et le snapshot intégral. Le runner final :

- conserve les frames, actions, sorties et métriques ;
- retire les prompts secrets complets ;
- extrait seulement la partie utile du scénario préparé ;
- utilise un raccourci de snapshot de streaming uniquement dans la QA ;
- ne modifie pas la persistance de production.

## 4. Campagnes finales

| Mode | PJ IA | Tours | Participation | Stalls |
|---|---:|---:|---|---:|
| Investigation/Horreur réaliste XIXe | 2 | 20 | 7 / 7 / 6 | 0 |
| Aventure fantastique | 3 | 18 | 5 / 5 / 4 / 4 | 0 |
| Cyberpunk | 2 | 20 | 7 / 7 / 6 | 0 |

Total : **58 tours**, **7 sièges PJ IA**, **58 beats MJ**.

## 5. Résultats agrégés

- Cadre ludique : **58/58 beats**.
- Questions génériques : **60 avant → 0 après**.
- Ratio moyen d'ouvertures uniques : **0,100 → 0,844**.
- Ratio moyen d'invitations uniques : **0,050 → 0,759**.
- Canaux sensoriels : **4/4 dans chaque mode**.
- Fuite de vérité cachée : **0**.
- Contamination de genre : **0**.
- Bifurcations suivies : **15 beats sur 15**.
- Continuité canonique reprise publiquement : **6 beats** — deux transformations successives par mode.
- Deux états successifs d'un lieu visibles dans chaque mode.
- Domination maximale d'un front : **≤ 0,333**.
- Scènes laissées actives afin d'éviter une résolution artificiellement accélérée.

## 6. Fichiers livrés

### Runtime

- `branch_demo/ludic_quality.py`
- intégration dans `branch_demo/engine.py`

### QA exécutable

- `qa/jdr_one_hour_multi_mode_playtest.py`
- `qa/jdr_ludic_quality_analyzer.py`
- `qa/render_v294_playtest_transcripts.py`
- `qa/run_v294_ludic_quality_campaign.sh`

### Artifacts

- `qa/artifacts/v294/baseline_metrics.json`
- `qa/artifacts/v294/final_analysis.json`
- trois JSON complets de session instrumentée ;
- trois transcripts Markdown.

### Tests

- `tests/test_v294_ludic_quality_coherence_ambience.py`

### Validation finale

- v294 dédié : **9/9 tests** ;
- noyau autoritatif et comportemental v277–v294 : **182/182 tests**, exécutés en trois processus bornés ;
- bloc historique supporté : **102 tests passés, 1 test v271 ancien explicitement désélectionné** ;
- analyse des trois campagnes : **PASS**, 58 tours et 58 beats MJ ;
- smoke HTTP réel : **Graphwrite-RPG 0.2.94**, 5 tours, scène résolue, sauvegarde réussie ;
- compilation Python, syntaxe JavaScript et syntaxe shell : **vertes**.

Le wrapper monolithique n'est pas présenté comme une preuve unique : l'environnement d'exécution coupe les longues chaînes de sous-processus. Les blocs ont donc été exécutés séparément, avec leurs résultats explicites.

### Delta v293 → v294

- **17 fichiers ajoutés** ;
- **5 fichiers modifiés** ;
- **0 fichier supprimé**.

## 7. Frontière de preuve

Les sorties proviennent d'un provider scripté. La passe démontre que le système :

- fournit un cadre de rythme et d'ambiance exploitable ;
- varie les formes sans appels supplémentaires ;
- réutilise le canon ;
- dose les révélations ;
- fait tourner fronts et pistes ;
- conserve les bifurcations ;
- ne fuit pas la vérité MJ.

Elle ne démontre pas qu'un modèle réel est amusant pendant une heure. L'absence de clé/provider réel dans l'environnement empêche cette affirmation. Les transcripts sont des preuves de contrat et de non-régression, pas une œuvre littéraire ni un playtest humain.

## 8. Verdict

**PASS — structural/prompt-contract ludic-quality gate.**

v294 retire plusieurs défauts qui auraient rendu une évaluation humaine difficile à interpréter. La prochaine évaluation réelle peut désormais porter sur la qualité propre du modèle, plutôt que sur un prompt live qui répétait mécaniquement les mêmes ouvertures et invitations.
