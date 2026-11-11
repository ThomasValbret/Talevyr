# Lot 8 — oppositions humaines, échanges et continuité de la table

Base : archive complète du lot 7, vérifiée par ses empreintes avant modification. L’audit initial de GraphWrite et les mécanismes existants ont servi à localiser les responsabilités. Le calcul des règles, les fiches par univers, les autorisations et l’enregistrement SQLite sont réutilisés.

## Changements concrets

| Sujet | Comportement précédent | Lot 8 |
|---|---|---|
| Défense sociale humaine | Résolue comme un jet secret du MJ | Demande explicite au joueur concerné, visible sur son plateau |
| Intervalle entre les jets | Pas d’attente distincte | Premier résultat et suite de l’action enregistrés ; aucune dépense ni conséquence avant le second jet |
| Suspension | Pas de procédure spécifique | L’un ou l’autre participant peut suspendre ; le premier jet reste historique sans valoir résolution |
| Liberté de réponse | Une traduction de marge pouvait impliquer concession ou révélation | Résultat mécanique annoncé ; paroles, secret, engagement et loyauté du PJ restent à sa décision |
| Propriétaire d’un jet | Le corps de commande était contrôlé avant que le moteur ne remplace l’acteur par celui de la demande | Vérification de la correspondance avec la demande réelle ; acteur omis rattaché au siège authentifié |
| Valeur imposée | Champ de test accessible aux joueurs sur l’API de lancer | Résultat imposé réservé à l’opérateur ; le plateau joueur demande un nouveau résultat serveur |
| Réponse aux commandes | Certaines réponses contenaient le workspace interne | Projection joueur explicite, également sur les commandes rejouées ; accès canonique conservé pour l’opérateur |
| Secret des oppositions | Le détail du jugement pouvait suivre la demande publique | Demande publique limitée aux informations nécessaires au lancer ; posture et profil adverse cachés |
| Plateau individuel | La dernière résolution globale pouvait afficher les dés de l’autre acteur | Dernier jet propre au personnage, avec rattachement à la demande et remise à zéro au changement de siège |
| Dialogue avec un humain | Un autre personnage ou le MJ pouvait répondre à sa place | Le message est partagé, puis attend le joueur visé |
| Question libre | Certains textes interrogatifs étaient traités comme une déclaration d’action | Question simple reconnue comme parole ; les tentatives mécaniques restent arbitrées |
| Répliques répétitives | Une longue réponse identique pouvait être acceptée à nouveau | Détection de répétition exacte normalisée et reprise bornée ; contexte visible récent élargi |
| Pause des compagnons | Attente peu explicite et durée fixe | Motif affiché, compte à rebours de lecture et préférence de rythme persistée |
| Première commande à l’ouverture | L’initialisation de l’automatisation pouvait concurrencer le message humain | Délai initial établi pendant le passage à la table |
| Actualisations désordonnées | Une réponse ancienne pouvait écraser la révision récente | Révision monotone dans chaque session côté navigateur |

## Responsabilités du code

| Fichier | Rôle |
|---|---|
| `branch_demo/social_opposition.py` | Suspendre une résolution en attendant le joueur, la reprendre avec son jet ou la retirer ; fournir un résumé public sans le contexte interne |
| `branch_demo/player_commands.py` | Transformer les reçus de commandes en données destinées au siège authentifié |
| `branch_demo/engine.py` | Réutiliser les formules et comparaisons existantes, différer la conséquence, préserver la réponse humaine et filtrer les demandes publiques |
| `branch_demo/table_round.py` | Annulation, rythme enregistré et raison publique de l’attente |
| `branch_demo/router.py` | Contrôle du propriétaire réel du lancer, restrictions des options de test et réglage du rythme |
| `table-dice-stage.js`, `table-round.js`, `table.js` | Affichage de l’opposition, résultat propre au siège, rythme visible, dialogue libre et révisions |

La suite différée est un document de données dans l’état de session ; ce n’est ni un processus en mémoire indispensable à la reprise, ni un deuxième moteur de règles. Elle est consommée dans la commande autoritaire du second lancer. Les mécanismes existants d’idempotence et de retour arrière en cas d’échec encadrent cette écriture.

```mermaid
flowchart TD
  A["Tentative sociale"] --> B["Premier jet enregistré"]
  B --> C{"Cible humaine ?"}
  C -->|Non| D["Défense secrète du PNJ"]
  C -->|Oui| E["Attente du clic de défense"]
  E -->|Lancer| F["Comparaison selon les règles"]
  D --> F
  E -->|Suspendre| G["Clôture sans conséquence"]
  F --> H["Une résolution persistée"]
  H --> I["Réponse laissée au joueur humain"]
```

Les échanges simples et les questions privées ne dépensent pas une action pendant l’attente. Une autre action mécanique est refusée explicitement jusqu’à la résolution ou à la suspension : on ne résout pas plus tard une ancienne opposition contre une situation déjà modifiée.

## Validation

**317 tests réussis** : 260 en Python et 57 en JavaScript.

`tests/test_talevyr_lot8.py` teste les deux sièges, l’absence de conséquence entre les jets, le résultat conservé après relecture, la défense d’un humain face à une initiative IA, les PNJ, les doubles commandes, les annulations des deux côtés, les tentatives de lancer pour autrui, les résultats imposés, les vues et reçus filtrés, les réponses humaines, la répétition bornée et le rythme enregistré.

`qa/test_lot8_table_ui.cjs` contrôle le plateau des deux participants, le bouton de suspension, le résultat affiché, l’échappement du texte, le changement de siège, les demandes en cours, le compte à rebours, le choix de rythme, l’interprétation des questions et les réponses réseau désordonnées.

`qa/test_lot8_http_ui.cjs` lance un vrai serveur et deux pages de table avec leurs scripts de production. Deux joueurs rejoignent, confirment leurs fiches, entrent en jeu, réalisent chacun leur lancer et poursuivent par une question adressée au second humain. Le test du lot 7 continue à traverser le parcours d’attaque libre depuis la préparation.

Les suites précédentes restent incluses. Le scénario longitudinal inspecte désormais l’état interne côté serveur, au lieu d’exiger sa présence dans une réponse joueur. Les tests de joueur n’imposent plus la valeur d’un dé à l’API ; les contrôles réservés à l’opérateur restent disponibles.

Aucun fournisseur payant n’a été sollicité. Les tests de scripts et de DOM ne constituent pas une vérification visuelle de navigateur. Les journaux et le décompte effectif figurent dans `qa/artifacts/lot8/results.json`.

## Suites prioritaires

1. Évaluer le rendu et la lisibilité sur les écrans réellement utilisés, puis jouer une session avec un fournisseur réel et relever ses erreurs de continuité.
2. Étendre l’interprétation des intentions à des paraphrases et actions composées, en conservant la clarification et l’autorité du moteur.
3. Définir une perception par lieu et par acteur avant de généraliser les actions cachées entre groupes séparés.
4. Renforcer les transitions entre scènes et les conséquences durables à partir de sessions observées, sans ajouter systématiquement de rôles ou d’appels IA.

Les anciens documents sont conservés comme historique. Ce paquet vise une nouvelle installation ; il ne fournit pas de migration d’anciennes sauvegardes.
