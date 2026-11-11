# Graphwrite-RPG v280 — Longitudinal Character Agency & Branch Fidelity

## 1. Mission

La v280 est la première passe après l'économie comportementale v279 qui cherche non plus seulement à **réduire le coût d'une interaction**, mais à vérifier que ce qui reste produit une table moins plate sur plusieurs tours.

Objectifs :

- empêcher les PJ IA de converger vers le même assistant serviable ;
- faire parvenir au modèle les différences de personnage déjà préparées par Graphwrite-RPG ;
- permettre désaccord, hésitation et contre-proposition sans ajouter de critic/judge ;
- préserver une trajectoire publique courte pour limiter les répétitions ;
- empêcher le MJ de ramener artificiellement une bifurcation vers le scénario préparé ;
- considérer une conséquence mécanique validée comme canonique ;
- supprimer les doubles actions implicites de compagnons/PNJ lorsque ceux-ci ont déjà leurs propres tours ;
- conserver le budget d'appels v279 comme invariant de non-régression.

Cette passe suit l'audit Graphwrite-RPG : les personnages doivent être évalués sur des trajectoires, l'agency humaine doit rester distincte de la qualité littéraire, et une couche agentique supplémentaire ne doit exister que si son bénéfice est démontré.

## 2. Baseline et version

Base : Graphwrite-RPG v279 (`0.2.79`).

Sortie : **Graphwrite-RPG `0.2.80`**.

Les frontières v277 et v278 restent inchangées : commandes autoritatives, OCC, capabilities, idempotence, provider effects durables et replay canonique exactly-once.

## 3. Défaut comportemental réel découvert : l'identité privée du roster était perdue

La fonction de normalisation des acteurs ne conservait pas plusieurs champs transmis par un roster personnalisé, notamment :

- `biography` ;
- `privateObjective` ;
- `secret` ;
- `privateBriefing` / `privateHandout` ;
- `secretRevelationPlan` ;
- `relationshipArcSeeds` ;
- `socialPosture`.

Cela signifiait qu'un test pouvait créer Bram et Sable avec deux objectifs incompatibles, puis les faire converger **avant même le premier appel modèle**, parce que ces différences n'atteignaient pas l'acteur normalisé.

v280 corrige cette perte de données. C'est une correction comportementale sans coût provider.

## 4. Les prompts spécifiques déjà construits sont désormais réellement utilisés

Graphwrite-RPG matérialisait déjà des prompt kits par personnage dans le `promptDossier`, mais le chemin d'action des PJ IA utilisait encore le prompt générique `companionDirectorPrompt`.

v280 réutilise désormais le kit propre à l'acteur lorsqu'il existe, avec fallback sur le prompt générique. Les éléments privés ne sont pas persistés dans ce kit public : objectif et secret sont ajoutés seulement au moment de l'appel du personnage concerné.

Le test avec le cast `frontier_company` vérifie que Sable reçoit bien son cadrage de scout et Bram son cadrage de shield-bearer, sans contamination croisée.

## 5. Agency du compagnon : objectif propre, désaccord autorisé, diversité locale

Le défaut v280 est :

```json
{
  "companionAgencyMode": "independent_character",
  "companionDiversityGuard": true
}
```

Le prompt d'un PJ IA rappelle brièvement :

- agir depuis son objectif, ses connaissances et son rapport au risque ;
- l'accord avec l'humain est facultatif ;
- refus, hésitation et contre-proposition sont valides ;
- ne pas révéler explicitement un objectif privé pour justifier son choix ;
- éviter de répéter son dernier mouvement ou de copier mécaniquement l'autre compagnon.

Aucun second appel de critique, planification ou validation n'a été ajouté.

## 6. Trajectoire publique courte par acteur

Nouveau `actorBehaviorRuntime` :

- `choiceCount` ;
- `lastChoice` ;
- quatre `recentChoices` au maximum ;
- round/turn ;
- texte public de l'action ;
- type d'action ;
- fingerprint ;
- provenance.

Cette trajectoire ne contient pas les objectifs/secrets privés. Elle sert uniquement à donner au personnage une mémoire très courte de **ce qu'il a publiquement choisi de faire**, et à lui montrer le dernier mouvement visible de ses pairs.

Cela réduit les répétitions sans créer une nouvelle architecture mémoire et sans nouvel appel.

## 7. Fin du « double-agir » implicite

L'inspection du moteur a montré qu'après une résolution, Graphwrite-RPG pouvait encore appeler :

```text
_companion_support_turn
_npc_pressure_turn
```

même lorsque PJ IA et PNJ possèdent déjà des tours explicites dans la machine de jeu.

Un compagnon pouvait donc :

1. agir pendant son tour réel ;
2. produire ensuite un bonus/malus de soutien implicite au tour d'un autre acteur.

Le défaut v280 devient :

```json
{"backgroundActorEffects": "turn_owned_only"}
```

Les acteurs ayant des tours agissent par leurs tours. Le comportement historique reste disponible avec :

```json
{"backgroundActorEffects": "ambient_legacy"}
```

Cette suppression réduit l'impression d'IA omniprésente et clarifie qui est responsable d'une conséquence.

## 8. MJ : bifurcation et conséquence sans agent supplémentaire

Le pipeline direct v279 reste à **un appel MJ**. v280 lui ajoute deux contraintes compactes :

### `gmBranchPolicy = follow_player_branch`

La préparation est un réservoir, pas une route obligatoire. Une bifurcation viable du joueur doit modifier la scène au lieu d'être reconduite artificiellement vers le scénario préparé.

### `gmFailurePolicy = commit_consequence`

Un résultat mécanique validé appartient au canon. Un échec ne doit pas être annulé cosmétique­ment dans le paragraphe suivant ; un succès peut aussi fermer ou transformer une route préparée.

Les modes historiques restent disponibles :

```text
scenario_guided_legacy
soft_failure_legacy
```

## 9. Confidentialité : correction d'une fuite dérivée révélée par la passe

Réparer `privateObjective`/`secret` a révélé un défaut réel de projection : certaines valeurs privées pouvaient être copiées dans `lastMemoryContext` puis réapparaître dans la vue joueur, alors que les champs structurés eux-mêmes étaient expurgés.

v280 ajoute une expurgation des **textes narratifs privés des autres acteurs** lorsqu'ils réapparaissent dans des projections dérivées.

Une première version était trop agressive et pouvait expurger un `activeActorId` si cet identifiant apparaissait dans une relation privée. Le gate historique v259 l'a détecté. La correction finale ne collecte que du texte narratif privé, jamais les identifiants relationnels, et ne scrubbe pas les données privées propres au viewer.

Résultat :

- les secrets/objectifs des autres PJ restent invisibles ;
- le joueur conserve son propre état privé ;
- les IDs publics nécessaires au turn loop restent intacts.

## 10. Probe longitudinal reproductible

Nouveau :

```bash
python qa/jdr_longitudinal_behavior_probe.py
```

Ce probe est explicitement **synthétique et structurel**. Il ne prétend pas démontrer la qualité d'un vrai modèle.

Résultat courant :

```text
roundsReached                  6
aiTurnActions                 11
Bram actions                   5
Bram unique first five         5
Sable actions                  6
Sable unique first five        5
mean cross-actor Jaccard       0.0435
Bram disagreement              true
Sable exploration              true
one companion call / AI turn   true
peer secret leak in prompts    false
private leak in human view     false
background actor effects       turn_owned_only
GM direct probe calls           1
GM branch cue                  true
GM failure cue                 true
```

Le probe vérifie donc un **câblage causal** : différences de personnage → prompts différents → trajectoires distinctes, sans critic additionnel.

## 11. Non-régression du budget v279

`qa/jdr_behavior_economy_probe.py` reste vert :

| chemin | appels | user-prompt chars |
|---|---:|---:|
| conversation claire adressée | **1** | 1719 |
| même chemin legacy | 4 | 7880 |
| ambiguïté contextuelle | 2 | 3320 |
| résolution MJ directe | **1** | 6018 |
| MJ legacy | 3 | 17725 |

v280 ajoute un peu de cadrage comportemental, mais ne réintroduit aucun agent/call supplémentaire.

## 12. QA

### Historique

Le groupe historique v245-v276 + launcher/security/privacy passe :

```text
103 passed
```

### Fondations récentes

Exécutées séparément dans des processus pytest frais :

```text
v277 authoritative boundary       5 passed
v278 durable provider effects     6 passed
v279 behavioral economy           7 passed
v280 longitudinal agency          8 passed
```

### Smoke HTTP

Toujours vert :

```text
status       ok
turns        5
sceneStatus  resolved
progress     4
clockTarget  4
```

Le wrapper monolithique de cette session reproduit la limitation déjà rencontrée : il exécute le smoke, les 103 historiques et v277, puis dépasse la durée du harness avant d'afficher les étapes suivantes. Ces étapes ont été rejouées séparément et sont vertes ; le rapport ne transforme pas cette limitation du runner en faux résultat monolithique.

Le `pytest` intégral de tout l'héritage n'est toujours pas revendiqué, l'environnement d'audit restant dépourvu de `langchain_core` pour certains anciens tests.

## 13. Ce que cette passe ne prouve pas

Elle ne prouve pas encore :

- qu'un vrai LLM maintient ces différences sur une heure ;
- que les joueurs humains perçoivent Bram et Sable comme deux personnes crédibles ;
- qu'un modèle respecte toujours un secret malgré un contexte hostile ;
- que la mémoire longue d'une campagne est correcte ;
- qu'un désaccord fréquent améliore le plaisir ;
- que les consignes de branch fidelity empêchent tous les rails narratifs.

Le probe scripted démontre le câblage et les invariants, pas la performance cognitive finale.

## 14. Suite logique

La prochaine validation comportementale devrait passer d'un provider scripted à un **harness multi-provider réel optionnel**, avec mêmes scénarios et mêmes métriques, puis à quelques sessions humaines contrebalancées. Avant cela, le prochain chantier structurel à forte valeur reste la **timeline canonique / mémoire par rôle**, car la différenciation longitudinale sera rapidement plafonnée si les agents ne savent pas distinguer ce qui s'est produit, ce qu'ils ont appris et ce qu'ils ignorent.
