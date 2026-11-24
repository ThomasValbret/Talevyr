# Graphwrite-RPG v297 — Rapport de passe QA avant test humain

## Verdict

**READY_FOR_FIRST_FORMATIVE_HUMAN_TEST**, avec deux limites explicites : aucun provider réel n'a été qualifié dans cet environnement et l'ergonomie humaine reste à observer. La passe ne justifie pas encore une bêta publique.

La campagne v297 a corrigé plusieurs défauts bloquants ou trompeurs que les suites antérieures ne rendaient pas visibles :

1. la salle d'attente pouvait échouer avec `ReferenceError: setHidden is not defined` ;
2. une URL de session inconnue pouvait rediriger vers une table vide ;
3. la vue joueur, bien qu'expurgée à plusieurs endroits, transportait encore presque tout le workspace et pouvait contenir des copies dérivées de la vérité cachée ;
4. le lobby public exposait une surface trop large ;
5. l'ancienne table empilait les outils de runtime et de régie au-dessus du jeu ;
6. setup, providers, attente et table ne formaient pas une hiérarchie visuelle suffisamment claire.

Ces défauts sont corrigés et couverts par des tests automatisés ainsi que par une campagne Chromium réelle.

## Périmètre

La passe couvre :

- absence de blocage reproductible dans le corridor principal ;
- cohérence de la génération automatique du scénario ;
- conservation des choix de l'hôte ;
- contrats de providers ;
- clarté du setup ;
- clarté de la salle d'attente ;
- table joueur ;
- confidentialité MJ/joueur ;
- desktop et mobile ;
- sauvegarde/reprise ;
- panne provider transitoire.

Elle ne modifie ni les doctrines de règles ni le contenu narratif de la v296.

## État initial observé

### Setup

La page de création occupait une colonne étroite et très longue au milieu d'un grand espace inutilisé. Les choix de jeu et les réglages provider restaient visuellement mêlés. Les captures de référence mesuraient :

```text
Desktop : 1440 × 6395
Mobile  :  390 × 8292
```

### Table

La table affichait successivement récit, réponses/expositions redondantes, croquis, vérité de résolution, runtime, transcript, jets et régie. La surface complète atteignait :

```text
Desktop : 1440 × 4834
Mobile  :  390 × 9368
```

La table était fonctionnelle, mais ressemblait davantage à un tableau de diagnostic qu'à une place de joueur.

### Salle d'attente

La salle d'attente pouvait afficher le runtime complet sous le lobby. Les catégories de vote dominaient l'écran. La préparation exposait encore des termes techniques. Un appel à `setHidden()` sans définition empêchait l'ouverture correcte dans le navigateur réel.

### Confidentialité

`/view` effectuait plusieurs redactions utiles, mais construisait encore sa réponse depuis une copie très large du workspace. Des structures comme le dossier de préparation, les plans, certains résumés et la vérité cachée pouvaient donc atteindre le navigateur joueur même lorsqu'elles n'étaient pas rendues visuellement.

## Corrections

### 1. Projection joueur en liste blanche

`get_game_view()` ne diffuse plus le workspace puis ne tente plus d'en retirer les secrets. Il construit explicitement la vue autorisée :

```text
identité publique de session
configuration utile au joueur
règles publiques
acteurs publics
scène publique
historique public
jets publics
fiche privée du joueur concerné
inventaire du joueur
mémoire temporelle autorisée
```

Sont absents :

```text
preparedScenario
promptDossier
campaignFoundry
worldFoundry
hiddenTruth
providerOverlay
plans provider
régie MJ/PNJ
runtimes canoniques internes
secrets des autres acteurs
```

Le lobby et le sync publics utilisent également des projections minimales. Une résolution secrète MJ ne révèle plus même l'existence de son jet.

### 2. Créateur de scénario et choix de l'hôte

Un doctor sans réseau exécute cinq configurations :

| Cas | Règles | Provider | Composition |
|---|---|---|---:|
| Investigation/Horreur | Graphwrite Investigation | Ollama local | 1 humain + 2 IA |
| Aventure fantastique | Graphwrite Adventure | LM Studio | 2 humains + 3 IA |
| Cyberpunk | Graphwrite Edge | Ollama Cloud | 1 humain + 2 IA |
| Steampunk | Graphwrite Investigation | OpenAI-compatible | 1 humain + 1 IA |
| Hard science | Graphwrite Edge | llama.cpp | 1 humain |

Tous conservent :

- type de jeu, univers et époque ;
- nombre de participants ;
- système recommandé ;
- provider, modèle, endpoint et variable de secret ;
- scénario riche minimal ;
- intégration de chaque PJ ;
- doctrine scénaristique du système de règles ;
- séparation des connaissances.

La dépendance `npc_and_cast → scenario_plan` est vérifiée. L'overlay provider rejoint le scénario live et son résumé.

### 3. Setup séparé

La page `/play` comporte maintenant deux domaines explicites :

```text
Créer une partie
- genre, ambiance, époque
- scénario
- humains, PJ IA, MJ
- règles et lobby

IA & génération
- provider, modèle, endpoint
- validation
- profil de coût
- autorité d'arbitrage
```

Le mode Simple masque les réglages de streaming, clarification, distribution avancée et gouvernance. Les outils experts restent disponibles sans être imposés au premier lancement.

La hauteur des captures devient :

```text
Desktop : 1440 × 2144  (-66,5 %)
Mobile  :  390 × 4351  (-47,5 %)
```

### 4. Salle d'attente compréhensible

La salle d'attente est une surface unique. Elle indique :

- la phase actuelle ;
- le code et lien à partager ;
- la tâche de préparation courante ;
- ce qui est prêt ;
- ce qui reste ;
- que chaque étape est sauvegardée ;
- que les choix de l'hôte restent appliqués ;
- comment reprendre en cas d'échec provider.

Les détails techniques et catégories de vote sont repliés. L'ancien panneau de runtime n'apparaît plus en parallèle.

### 5. Table joueur

La table normale présente :

- narration centrale ;
- déclaration libre ;
- fiche et ressources ;
- inventaire ;
- tour en cours ;
- dés ;
- notes locales ;
- journal et récupération repliés.

Trois thèmes sont disponibles : Nocturne, Parchemin et Orbital. Le thème et les notes survivent au rechargement local. Un jet libre affiche un dé animé directement sur la table.

La hauteur des captures devient :

```text
Desktop : 1440 × 1867  (-61,4 %)
Mobile  :  390 × 3427  (-63,4 %)
```

Les contrôles de join et de lobby disparaissent lorsqu'un joueur est effectivement en jeu.

### 6. Récupération

Une session inconnue sur `/play?session=...` reste sur le créateur de partie au lieu de rediriger vers une table vide. Les erreurs de déclaration conservent le texte saisi et affichent une voie de reprise. Journal et outils de récupération sont présents mais non saillants tant qu'aucun problème n'existe.

## Résultats exécutés

### Gate v297

```text
15 passed
```

### Modernes v277 → v297

Exécution fichier par fichier, en processus propres :

```text
231 passed
0 fichier en échec
```

Deux lots longs se sont suspendus avant la sortie de v284-2 puis de v296. Ces fichiers, relancés isolément, ont terminé respectivement en `10 passed` et `13 passed`. Le défaut appartient au wrapper qui accumule les sous-processus, pas aux assertions du produit.

### Historique supporté

```text
102 passed
1 deselected
```

Le test v271 désélectionné est le helper ancien déjà documenté : il peut s'arrêter sur un PNJ automatisable tout en affirmant avoir atteint l'humain.

### Scénario/provider

```text
5 cas
5 verts
0 appel réseau
```

### Corridor de jeu

```text
12 tours demandés
12 avancés
round 5 atteint
1 panne provider injectée
reprise réussie
clarification pendante : non
save/reload : oui
```

### Navigateur

```text
30 contrôles Chromium
30 verts
6 captures desktop/mobile
0 erreur console
0 pageerror
```

### Probes réexécutés

Seize probes comportementaux sont verts, de v279 à v293 puis v297. Les analyseurs v294, v295 et v296 sont également verts sur leurs artefacts livrés :

```text
v294 : 58 tours/beats, 3 modes
v295 : 36 beats, 109 détails, 3 fils facultatifs
v296 : 12 transitions, 4500 minutes de jeu, 24 avancées de fronts
```

### Smoke HTTP réel

```text
Graphwrite-RPG 0.2.97
turns        5
sceneStatus  resolved
progress     4 / 4
save         ok
```

## Provider matrix

| Provider | Contrat | Vérification navigateur | Réseau réel |
|---|---:|---:|---:|
| Ollama local | oui | oui | non |
| Ollama Cloud direct | oui | oui | non, clé absente |
| LM Studio | oui | oui | non |
| llama.cpp | oui | oui | non |
| OpenAI-compatible | oui | oui | non |
| OpenAI | oui | doctor CLI | non, clé absente |

Le verdict ne contient donc aucune affirmation sur la qualité ou la latence d'un modèle réel.

## Critères d'entrée en test humain

Les critères techniques suivants sont satisfaits :

```text
✓ setup charge et reste lisible sur desktop/mobile
✓ choix du jeu séparés de la technique provider
✓ choix de l'hôte conservés
✓ scénario riche et doctrine de règles câblés
✓ salle d'attente identifiable
✓ progrès et attente compréhensibles
✓ résultat intermédiaire sauvegardé
✓ table joueur centrée sur le jeu
✓ régie et diagnostics non saillants
✓ dés, inventaire, notes et déclaration présents
✓ aucune fuite backstage ciblée dans les vues joueur/publiques
✓ tour de jeu continu après une panne provider simulée
✓ URL de reprise invalide non bloquante
```

## Limites avant interprétation humaine

Cette passe ne répond pas encore à :

- le vocabulaire est-il immédiatement compris par un novice ?
- la distinction attente/préparation/table est-elle comprise sans explication ?
- le temps vers la première action est-il acceptable avec un vrai provider ?
- les trois thèmes sont-ils plaisants et suffisamment distincts ?
- la densité du récit, de la fiche et du rail droit est-elle confortable pendant une heure ?
- les notes locales suffisent-elles ou faut-il une synchronisation volontaire ?
- les dés animés donnent-ils une sensation de table convaincante ?
- la navigation clavier et lecteur d'écran est-elle réellement utilisable ?

Le premier test humain doit donc être formatif : observation des hésitations, verbalisation à voix haute, chronométrage des étapes et entretien court après la première scène.

## Verdict final

La v297 supprime les principaux obstacles connus à un premier test humain : blocage de salle d'attente, table vide sur reprise invalide, surcharge visuelle et fuite de régie dans la projection joueur. Elle ne prouve pas encore la qualité d'usage, mais elle rend enfin cette qualité **mesurable par un humain sans que l'expérience soit dominée par des défauts évidents de plomberie**.

## Delta exact v296 → v297

Comparaison par hash, après retrait des caches, bases temporaires et fixtures polluées par les tests :

```text
22 fichiers ajoutés
11 fichiers modifiés
0 fichier supprimé
```

La passe conserve donc l'architecture existante et corrige principalement les projections, le setup, la salle d'attente, la table joueur et la QA navigateur.
