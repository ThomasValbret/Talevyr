# v294 — Guide de qualité ludique, cohérence et ambiance

## 1. Finalité

v294 traite un problème différent de la richesse du dossier MJ. v292–v293 démontraient qu'un scénario riche pouvait être généré, stocké, sélectionné et fourni au MJ. Elles ne garantissaient pas qu'une heure de jeu resterait variée, cohérente et atmosphérique.

Le défaut reproduit avant v294 était le suivant :

```text
scénario riche
→ même type d'ouverture
→ même question finale
→ deux canaux sensoriels alternés
→ piste/front souvent répété
→ conséquence canonique présente dans l'état mais peu reprise dans la prose
```

v294 introduit une couche déterministe et bornée entre la situation courante et l'appel MJ existant. Elle ne remplace pas la narration et n'ajoute aucun appel de modèle.

## 2. Runtime caché

`ludicQualityRuntime` conserve uniquement de petits historiques de travail :

- six ouvertures récentes ;
- six invitations récentes ;
- six formes de question ;
- six canaux sensoriels ;
- huit phases ;
- douze empreintes de beats ;
- compteurs bornés d'usage des pistes et fronts ;
- branche joueur active ;
- dernière sélection de scénario ;
- dernier cadre de prompt.

Ce runtime est une aide de mise en scène. Il n'est ni une source de vérité canonique, ni une mémoire de personnage, ni un état public.

## 3. Cadre ludique par beat

Le MJ reçoit un cadre compact de la forme :

```text
phase=exploration
sensory=touch
motif=physical contact that makes position and risk legible
reveal=suggestive
question=method
continuity=Location · Pont de verre condition:collapsed, accessible:false
frontPulse=none
branch=...
avoid=opener précédent / question précédente
```

Ce cadre demande au MJ de :

1. utiliser un seul ancrage sensoriel concret ;
2. faire en sorte que l'acteur courant change matériellement la situation ;
3. respecter les faits canoniques pertinents ;
4. varier l'ouverture et l'invitation ;
5. respecter le plafond de révélation ;
6. ne jamais abandonner une branche joueur pour satisfaire la préparation.

## 4. Rythme

Phases disponibles :

- `orientation` ;
- `exploration` ;
- `relationship` ;
- `pressure` ;
- `revelation` ;
- `breath` ;
- `development` ;
- `climax`.

La phase dépend de l'état de scène, de l'issue, du type d'action et de l'action libre. Une scène proche de son climax peut rester dangereuse sans produire huit narrations consécutives disant que « tout devient décisif ». Après des climax rapprochés, le runtime autorise un beat d'exploration, de relation, de pression ou de respiration.

## 5. Révélations

Les stages sont monotones :

```text
concealed
→ suggestive
→ converging
→ earned_partial
```

Conditions minimales par défaut :

- `suggestive` : au moins deux pistes distinctes engagées et quatre beats ;
- `converging` : au moins trois pistes et dix beats ;
- `earned_partial` : révélation canonique explicite, ou quatre à cinq pistes et seize beats.

Présenter une piste au MJ ne signifie pas que les joueurs l'ont découverte. L'engagement n'est compté que lorsque l'action vise réellement son type d'information ou qu'une action structurée de recherche/observation le justifie.

Même `earned_partial` n'autorise pas le dump de la vérité cachée complète.

## 6. Fronts et pistes

La sélection combine :

- pertinence par rapport à l'action ;
- récence de la piste ;
- fréquence d'usage ;
- récence et fréquence du front associé ;
- rotation déterministe.

Une piste pertinente reste favorisée, mais son front ne peut plus monopoliser mécaniquement la campagne pendant vingt beats. Un `frontPulse` périodique peut signaler une évolution hors champ ; il reste facultatif et ne détourne jamais la scène.

## 7. Cohérence canonique

La couche recherche uniquement des faits `consequence.*` dans la timeline canonique. Elle préfère un fait dont le vocabulaire correspond à l'action actuelle, puis le fait le plus récent.

Exemples testés :

```text
Salle des archives
sealed / accessible:false
→ plus tard
forced_open / accessible:true
```

```text
Pont de verre
collapsed / accessible:false
→ plus tard
provisional_crossing / accessible:true
```

```text
Relais neuf
compromised / accessible:false
→ plus tard
isolated / accessible:true
```

Les deux versions successives doivent pouvoir apparaître au bon moment dans le cadre MJ et dans la narration publique. Les anciennes versions restent archivées par le système canonique v281–v282.

## 8. Bifurcations

Une bifurcation explicite active une branche pendant plusieurs beats. Les formulations trop générales ne sont pas prises pour un changement de route. Par exemple :

```text
« Je quitte la piste officielle »
→ bifurcation

« Je mets cette explication à l'épreuve au lieu de la croire »
→ pas une bifurcation spatiale/scénaristique
```

Le MJ reçoit la consigne de faire réagir causalement les acteurs existants autour de la nouvelle voie, sans réinjecter artificiellement l'ancienne route.

## 9. Ambiance

Chaque famille de jeu possède une palette de canaux, pas des phrases imposées :

- Investigation/Horreur : son, lumière, air, toucher matériel ;
- Fantasy Adventure : son, lumière, air, contact avec le terrain et les objets ;
- Cyberpunk : son d'infrastructure, lumière de statut, air industriel, retour haptique ;
- Gothic : voix, lumière, air, geste social ;
- fallback générique.

La consigne est de produire un détail court ayant une fonction de jeu : localiser une menace, signaler un accès, matérialiser une preuve, communiquer un statut ou rendre une position lisible. Une ambiance décorative longue et indépendante de l'action reste déconseillée.

## 10. QA longue

Le runner exécute trois sessions :

| Mode | Participants | Tours | Rounds approximatifs |
|---|---:|---:|---:|
| Investigation/Horreur réaliste | 1 humain + 2 PJ IA | 20 | 7 |
| Aventure fantastique | 1 humain + 3 PJ IA | 18 | 5 |
| Cyberpunk | 1 humain + 2 PJ IA | 20 | 7 |

Ce nombre représente un ordre de grandeur d'une heure de table : davantage de tours par participant dans les tables à trois sièges, et un tour complet plus long dans la table à quatre sièges.

Le script injecte deux transformations canoniques successives, force plusieurs bifurcations, utilise plusieurs types d'actions et conserve la scène active afin d'observer la tenue du rythme plutôt qu'une résolution accélérée.

## 11. Commandes

Campagne complète :

```bash
bash qa/run_v294_ludic_quality_campaign.sh
```

Un seul mode :

```bash
GRAPHWRITE_ROOT=. python qa/jdr_one_hour_multi_mode_playtest.py \
  --turns 20 \
  --case cyberpunk \
  --label local-cyber \
  --output /tmp/cyber.json
```

Analyse seule :

```bash
python qa/jdr_ludic_quality_analyzer.py
```

Régénération des transcripts :

```bash
python qa/render_v294_playtest_transcripts.py
```

## 12. Limites

Le fournisseur QA est volontairement scripté et littéral. Il sert à déterminer si le runtime lui fournit les bons signaux et s'il peut les utiliser sans fuite ou contradiction. Il ne mesure pas :

- la qualité littéraire d'un modèle réel ;
- le plaisir humain ;
- la justesse émotionnelle ;
- la capacité à improviser une bifurcation réellement imprévue sur une heure ;
- le coût et la latence d'un provider distant réel.

La prochaine qualification empirique devra utiliser un ou plusieurs modèles réels puis un protocole humain. v294 rend cette évaluation interprétable : un échec ne pourra plus être confondu avec l'absence de cadre, de continuité ou de variété dans le runtime.
