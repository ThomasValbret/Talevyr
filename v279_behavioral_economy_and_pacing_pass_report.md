# Graphwrite-RPG v279 — Behavioral Economy & Pacing

## 1. Mission

La passe v279 traite la priorité comportementale qui suit les fondations v277 (commandes autoritatives) et v278 (effets provider durables) : **obtenir davantage de jeu utile par appel de modèle, réduire les interventions redondantes et préserver la liberté d'expression sans transformer la table en pipeline d'agents**.

Elle suit directement le diagnostic de l'audit Graphwrite-RPG : le pipeline v276 de clarification pouvait ajouter deux appels avant le véritable destinataire, le MJ pouvait répondre avant un personnage explicitement interpellé, et le pipeline MJ normal pouvait mobiliser plusieurs rôles LLM pour une conséquence déjà déterminée par le moteur. L'audit recommande explicitement de maximiser « le jeu obtenu par appel de modèle », de conserver les architectures plus agentiques comme option mesurée et de distinguer l'intention du locuteur du contexte privé du destinataire.

Cette passe n'est **pas** une refonte de la personnalité, de la mémoire longue, des règles ou de la direction de campagne. Elle resserre les chemins fréquents existants.

## 2. Baseline

Base de travail : Graphwrite-RPG v278 (`0.2.78`).

État de sortie : Graphwrite-RPG `0.2.79`.

Les invariants de v277/v278 restent inchangés : capacité de siège, révision attendue, `commandId`, ledger d'effets provider, replay durable et exactly-once au niveau de l'application canonique.

## 3. Décisions comportementales

### 3.1 Clarification : hybride, locale d'abord, un seul contrôle sémantique si nécessaire

Le défaut v276 était :

```text
message
→ LLM juge de clarté
→ LLM reformule avec contexte du destinataire
→ destinataire réel
```

Le chemin v279 par défaut est :

```text
message
→ tri local conservateur
   ├─ clairement compréhensible → continuer, 0 appel de clarification
   ├─ manifestement inutilisable → demander de répéter, 0 appel modèle
   └─ référent contextuel plausible → 1 contrôle sémantique structuré
→ destinataire réel
```

Le tri local ne tente pas d'interpréter des formulations difficiles. Il ne court-circuite le modèle que dans les cas à forte confiance. Par exemple :

- `Ouvre la porte.` → clair localement ;
- `Vite !` → clair localement, avec correction d'un faux positif possible de l'ancienne logique de sous-chaînes ;
- `Ça.` → insuffisant, répétition demandée sans dépenser un tour ;
- `Mets-le près de l’autre.` → contrôle sémantique unique, car le référent dépend du contexte.

Le mode `legacy_two_stage` demeure disponible explicitement.

### 3.2 Fin du mélange entre intention du locuteur et secret du destinataire

Le nouveau contrôle sémantique ne reçoit que :

- l'identité publique du destinataire ;
- son rôle public ;
- la scène ;
- le contexte récent visible du locuteur.

Il ne reçoit **ni la biographie privée ni l'objectif privé du destinataire**. La question « que voulait dire le joueur ? » n'est donc plus biaisée par ce que le PJ IA sait secrètement.

Le contexte privé du personnage n'entre qu'ensuite, au moment où ce personnage décide de répondre.

### 3.3 Conversation adressée : le destinataire répond, le MJ ne fait plus écho

Ancien comportement fréquent :

```text
Humain → "Sable, peux-tu... ?"
MJ → réaction
Sable → réponse
```

Nouveau défaut :

```text
Humain → "Sable, peux-tu... ?"
Sable → réponse
```

Cette optimisation n'est appliquée que lorsqu'un destinataire est **explicitement** indiqué (`addressedToActorId` / `targetActorId`). Sans destinataire explicite, Graphwrite-RPG ne choisit plus arbitrairement un PNJ/PJ IA auquel faire répondre la scène en plus du MJ : la réaction ambiante reste au MJ.

Le personnage reçoit un contexte de dialogue court, ses propres éléments de personnage et une consigne nette : répondre dans son rôle sans inventer de nouveaux faits canoniques ni arbitrer les règles. Les questions naturelles sont désormais acceptées dans une réplique ; l'ancien validateur générique avait tendance à les rejeter.

Le mode historique `gm_then_responder_legacy` reste disponible.

### 3.4 MJ : un appel composite par défaut au lieu de rules → narrator → GM

Le moteur calcule déjà les éléments déterministes de l'action avant la génération publique : résolution, jet, progression, conséquences mécaniques et contraintes de scène sont préparés côté runtime. La succession de trois générations LLM :

```text
rules_arbiter
→ narrator
→ gm_presenter
```

était donc coûteuse pour le chemin normal et faisait repasser plusieurs fois des informations très proches dans des prompts différents.

v279 utilise par défaut :

```text
résolution déterministe du moteur
→ 1 prompt MJ composite
→ narration publique
```

Le pipeline `layered_legacy` reste disponible comme profil expérimental. Il n'est plus présenté comme nécessaire au fonctionnement normal.

### 3.5 Prompt MJ : retirer le contexte ancien intégral qui répétait l'ouverture

Le prompt par tour ne recopie plus l'intégralité de `scenarioFrame` historique. Le système conserve :

- résumé du scénario préparé ;
- scène et objectif courants ;
- danger/pression ;
- journal récent ;
- mémoire récupérée ;
- contraintes MJ utiles ;
- une projection compacte des éléments de préparation encore actifs.

Cela réduit les répétitions et surtout le risque que le MJ soit sans cesse ré-ancré sur l'ouverture du scénario plutôt que sur l'état actuel.

Le runtime de préparation complet reste dans l'état ; il n'est pas supprimé. Seule sa projection dans chaque appel courant est resserrée.

## 4. Politique explicite et réversibilité

Nouveau `branch_demo/behavior_policy.py` :

```json
{
  "version": "game_behavior_policy_v1",
  "gmTurnPipeline": "direct",
  "conversationResponseMode": "recipient_first",
  "gmOverlayOnManualContinue": true
}
```

Alternatives conservées :

```json
{
  "gmTurnPipeline": "layered_legacy",
  "conversationResponseMode": "gm_then_responder_legacy"
}
```

Et pour la clarification :

```text
hybrid_single_pass   ← défaut
 deterministic_only ← profil sans LLM de clarification
 legacy_two_stage    ← comportement v276
```

La passe simplifie donc le défaut sans effacer les mécanismes historiques utiles aux comparaisons A/B.

## 5. Mesures reproductibles

Un nouveau probe est livré :

```bash
python qa/jdr_behavior_economy_probe.py
```

Résultat reproduit sur la v279 courante :

| Chemin | Appels LLM | Caractères user-prompt |
|---|---:|---:|
| conversation claire, destinataire explicite — **défaut v279** | **1** | **1 077** |
| même conversation — legacy | 4 | 7 173 |
| ambiguïté contextuelle courte — défaut v279 | 2 | 2 678 |
| résolution MJ mécanique — **défaut v279** | **1** | **5 616** |
| même résolution — pipeline legacy | 3 | 16 519 |

Sur la baseline v278 intacte utilisée pendant la passe, le même type de conversation claire produisait quatre appels (clarification 1 + clarification 2 + MJ + personnage). Une résolution MJ représentative produisait trois appels. Le changement de structure, et non une simple réduction de caractères, est donc le gain principal.

Le cas `Ça.` produit désormais **zéro appel provider**, déclenche la demande de répétition et ne consomme ni tour ni progression de scène.

## 6. Ce qui n'a volontairement PAS été simplifié

### 6.1 Les gros constructeurs Python de régie

Ils restent difficiles à maintenir, mais un micro-benchmark local pendant cette passe a donné des ordres de grandeur de quelques millisecondes :

- construction de préparation cachée : ~3 ms médian ;
- refresh de systèmes runtime : ~5–6 ms médian ;
- collecte mémoire : ~2 ms médian.

Ils ne sont donc pas la source principale de lenteur ressentie face à des appels modèle de plusieurs centaines de millisecondes ou secondes. Les supprimer maintenant aurait un ratio risque/bénéfice défavorable. Ils restent une dette d'architecture, pas une priorité de pacing.

### 6.2 L'avance automatique des PJ IA

L'audit recommande à terme de rendre l'avance IA normale automatique et de reléguer « Faire avancer IA/PNJ » au recovery. La v279 **ne l'active pas naïvement**.

Raison : plusieurs clients autorisés possèdent aujourd'hui la capability d'avance IA. Si chacun déclenchait une automation locale, l'OCC v277 empêcherait les corruptions mais provoquerait des courses et des `409` inutiles. Il faut d'abord un propriétaire/lease d'automation ou un scheduler autoritatif serveur. Conserver le bouton manuel est, pour cette passe, moins mauvais qu'introduire une concurrence comportementale cachée.

### 6.3 La mémoire longue et la personnalité des PJ IA

Aucun raccourci n'a été ajouté. La différenciation longue, les engagements, relations et croyances restent un chantier distinct ; réduire le nombre d'appels ne doit pas servir à prétendre que cette profondeur existe déjà.

## 7. QA

### Nouveaux tests v279

`tests/test_v279_behavioral_economy_and_pacing.py` couvre :

1. conversation claire explicitement adressée → un seul appel au destinataire ;
2. ambiguïté manifeste → répétition sans provider ni consommation de tour ;
3. référent contextuel → un seul semantic gate, sans secret du destinataire ;
4. non-régression du tri local (`Vite !`) ;
5. parole ambiante → MJ seul, pas de fan-out arbitraire ;
6. résolution MJ → un appel et prompt compact ;
7. disponibilité explicite de tout le chemin legacy.

Résultats :

```text
v277 authoritative boundary        5 passed
v278 durable provider effects      6 passed
v279 behavioral economy            7 passed
```

Les tests historiques qui étaient spécifiquement écrits pour prouver le comportement ancien (double clarification ou MJ+responder) demandent désormais **explicitement** la politique legacy. Ils ne forcent plus le défaut produit à conserver un comportement que la passe cherche justement à améliorer.

Le groupe historique du release gate reste vert :

```text
103 passed
```

Le smoke HTTP réel reste vert :

```text
status       ok
turns        5
sceneStatus  resolved
progress     4
clockTarget  4
```

Le wrapper complet du gate est parfois coupé par le harness de cette session après le bloc historique lorsqu'il garde un processus long vivant. Les étages v277, v278 et v279 ont donc également été exécutés séparément ; ils sont tous verts. Le gate conserve néanmoins tous ces étages pour un CI normal.

## 8. Fichiers principaux modifiés/ajoutés

Ajouts :

- `branch_demo/behavior_policy.py`
- `tests/test_v279_behavioral_economy_and_pacing.py`
- `qa/jdr_behavior_economy_probe.py`
- `docs/jdr_behavioral_economy_and_pacing_guide.md`
- `CHANGELOG_v279_BEHAVIORAL_ECONOMY_AND_PACING.md`
- ce rapport.

Modifications principales :

- `branch_demo/clarification.py`
- `branch_demo/engine.py`
- `branch_demo/router.py`
- `branch_demo_static/play-assets/play.js`
- tests historiques v260/v261/v267/v269/v276 pour rendre leur attente legacy explicite ;
- `qa/run_jdr_release_gate.sh`
- metadata version/README.

## 9. Verdict de passe

v279 retire principalement **de l'orchestration qui intervenait entre le joueur et le jeu** :

- pas de compréhension LLM quand la phrase est trivialement claire ;
- pas de reformulation secrètement biaisée par le destinataire ;
- pas de commentaire MJ avant chaque réponse directe d'un personnage ;
- pas de trois voix LLM successives pour produire une conséquence que le moteur a déjà structurée ;
- moins de contexte ancien recopié à chaque tour.

Le résultat recherché n'est pas « moins d'IA » en soi. C'est **moins d'IA intermédiaire et davantage d'IA au point où elle produit effectivement du jeu : décision du personnage ou présentation du MJ**.

La prochaine passe comportementale devrait maintenant mesurer la qualité de cette simplification sur des **trajectoires de plusieurs rounds** : répétitivité des PJ IA, métajeu, initiative, qualité des désaccords, respect de l'échec et agency humaine. Elle ne devrait pas réintroduire des couches de critique/réflexion par défaut sans gain comportemental mesuré.
