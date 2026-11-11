# Talevyr — lot 6 : rythme, langue et connaissances

Le lot 6 reprend l’application livrée au lot 5. Il réutilise son moteur de règles, les fiches chiffrées, la préparation asynchrone, les rôles IA, les connexions enregistrées et les sauvegardes. Il ne crée ni second MJ indépendant ni seconde base mémoire.

## Réponse aux retours de partie

| Retour | Changement livré | Limite à connaître |
|---|---|---|
| Les autres personnages ne jouent pas | Initiatives automatiques bornées des PJ IA et PNJ présents ; bouton visible pour laisser la main ; actions humaines possibles hors ordre en scène libre | Jets en attente, réactions et scènes structurées restent contraignants. Un appel en cours n’est pas annulé par une nouvelle saisie. |
| Début et narration bilingues | Choix français/anglais transmis aux rôles et à la préparation ; annonces d’action françaises ; vocabulaire de fiches anglais pour les termes intégrés ; garde de langue des réponses ; graines manifestement dans l’autre langue remplacées par un cadrage local | La détection locale de langue est heuristique. Les noms propres et le contenu personnalisé ne sont pas une traduction professionnelle. Certains panneaux techniques historiques restent en anglais. |
| Ambiance de table répétitive | Suppression des impulsions narratives automatiques quand le remplissage est désactivé ; consigne de décrire des événements concrets ; disparition des doublons « X tente une action » dans le récit | Un modèle peut encore produire une tournure répétitive ; il n’existe pas de garantie stylistique absolue. |
| Deux rôles IA et réglages incomplets | Explication des rôles gardés en mémoire ; connexion « IA principale » ; sélecteurs de modèles et gestion des clés dans les blocs avancés | « Rôle déclaré », « modèle chargé » et « appel réellement exécuté » restent trois choses différentes. |
| Embeddings désactivés | Activés par défaut, connexion héritée du MJ, `text-embedding-3-small` pour OpenAI ; clé indépendante possible ; test facultatif ; repli textuel | Un fournisseur local doit disposer d’un modèle adapté. Une activation n’est pas la preuve d’un appel réussi. |
| Ouvertures toujours en crise | Sept choix, dont quatre formes calmes et un choix classique variant avec la graine ; pression initiale différée et retrait des marqueurs de crise actifs | Le modèle chargé du scénario doit respecter le contrat d’ouverture ; l’intrigue préparée reste disponible pour la suite. |
| Connaissances privées et compétences | Onglet privé, connaissances communes et personnelles, faits acquis, seuils de compétence/métier, questions hors tour, partage volontaire et sauvegarde | Les connaissances non préparées ou non acquises ne sont pas inventées. La gestion générale des gestes secrets et des scènes simultanées n’est pas terminée. |

## Architecture parcourue

```mermaid
flowchart TD
  Setup["Paramètres et connexions"] --> Prep["Monde, scénario et fiches"]
  Prep --> State["État de session SQLite"]
  Table["Table et saisie des joueurs"] --> Commands["Commandes authentifiées et révisions"]
  Commands --> Flow["Rythme et règles"]
  Flow --> Roles["Rôles IA existants"]
  Roles --> State
  Flow --> State
  Commands --> Knowledge["Registre privé et droits de connaissance"]
  Knowledge --> State
  State --> View["Vue filtrée du joueur"]
  View --> Table
  Roles --> Retrieval["Recherche documentaire filtrée"]
  Retrieval --> Memory["Index lexical et vecteurs SQLite"]
```

Le point d’entrée reste `branch_demo/router.py`, avec les capacités, les identifiants de commande et les révisions de `session_authority.py`. Les nouveautés de table sont regroupées dans `table_round.py`. Les choix d’ouverture et d’héritage de connexion sont dans `launch_round.py`. Le reste s’intègre au moteur existant.

## Rythme réel de la table

En scène libre, le personnage qui déclare une action prend la main pour cette action, sans avoir à faire passer tous les humains silencieux. Les budgets et résolutions continuent de passer par le moteur. Une réaction ou un jet déjà demandé empêche ce changement de main.

Une initiative automatique s’effectue au maximum toutes les vingt secondes. En scène libre, une intervention automatique est autorisée au début, puis après un nouveau message public humain ou un clic explicite pour laisser la main. Elle ne déclenche pas une conversation infinie entre IA. Les personnages IA et les PNJ présents sont parcourus à tour de rôle. Leurs objectifs, leurs fiches, leurs comportements et leur contexte filtré proviennent des mécanismes existants.

En scène structurée, l’ordre reste respecté : les acteurs IA successifs peuvent prendre leur tour après les pauses, et un humain conserve son tour tant qu’il n’agit pas ou ne passe pas. Les jets publics demandés à un acteur IA sont résolus par le chemin d’automatisation existant.

Les navigateurs annoncent la saisie au serveur. Une présence de saisie expire en cas de déconnexion ; elle n’immobilise pas définitivement la partie. Le renouvellement cesse après une longue interruption de saisie. La pause des initiatives est partagée entre les navigateurs et sauvegardée. Une simple vérification inactive ne crée plus une nouvelle révision de session.

## Ce que signifient les huit rôles

| Rôle | Responsabilité existante |
|---|---|
| `world_foundry` | Cadre et contraintes du monde |
| `campaign_architect` | Plan du scénario et préparation |
| `rules_arbiter` | Appui d’arbitrage, complété par les règles déterministes |
| `perception_dispatcher` | Politique de perception et d’accès aux informations |
| `npc_director` | Interprétation des PNJ |
| `companion_director` | Choix et interprétation des PJ IA |
| `narrator` | Présentation narrative lorsque le chemin choisi l’utilise |
| `gm_presenter` | Voix du MJ à la table |

Les deux rôles cochés par défaut dans « Rôles gardés en mémoire » étaient une politique de maintien en mémoire. Ils ne représentaient pas deux personnages, ni les seuls rôles autorisés. Le chemin ordinaire privilégie un appel direct au MJ ; il ne fait pas huit appels à chaque phrase. Plusieurs rôles peuvent utiliser le même petit modèle, ou être attribués à des modèles distincts. Les règles, la recherche lexicale et les permissions de connaissance ne nécessitent pas un LLM supplémentaire.

Les blocs avancés utilisent maintenant les mêmes contrôles de connexion que le lancement : clé enregistrée, liste de modèles et adresses officielles préconfigurées. L’héritage de clé est limité au même fournisseur et au même point de terminaison. Les références de clés sont conservées côté navigateur ; les secrets restent sur l’installation serveur, conformément au lot 3.

## Mémoire : ce qui est réellement stocké

| Couche | Contenu | Nécessite des embeddings ? |
|---|---|---|
| Session SQLite | Monde courant, acteurs, fiches, tours, préparation, registres privés | Non |
| Chronologie canonique | Événements, faits, conséquences et croyances des personnages | Non |
| Documents mémoire | Lore, règles, biographies et notes classées par collection | Non |
| Recherche lexicale | Mots, résumés et catégories calculés localement | Non |
| Recherche vectorielle | Proximité de sens entre une question et des fragments de documents | Oui |
| Registre privé du lot 6 | Preuves autorisées, questions et réponses personnelles | Non |

`db/__init__.py` appelle `init_db()`. Les créations de tables sont idempotentes. Il n’y a pas de serveur PostgreSQL ou de base vectorielle externe à installer. Les vecteurs sont conservés dans les métadonnées des entrées de mémoire SQLite ; le modèle, le fournisseur et le contenu contribuent à leur empreinte d’invalidation.

La récupération combine les résultats vectoriels et lexicaux. Une recherche vectorielle utilise une représentation de la question et peut indexer jusqu’à 64 fragments encore manquants ; les vecteurs documentaires sont ensuite réutilisés. Une erreur de fournisseur laisse fonctionner la recherche lexicale. Le classement et les résumés de repli sont locaux, pas un classificateur LLM facturé séparément.

OpenAI publie `text-embedding-3-small` à **0,02 USD par million de tokens d’entrée** au tarif standard consulté le 1er novembre 2026. C’est le modèle d’embeddings OpenAI le moins cher parmi les modèles comparés dans sa documentation ; il constitue le choix proposé, sans prétendre être optimal pour tous les corpus. L’embedding n’est donc pas gratuit. Un serveur local n’entraîne pas de facture API externe, mais consomme les ressources de la machine.

Sources officielles : [modèle](https://developers.openai.com/api/docs/models/text-embedding-3-small), [guide des embeddings](https://developers.openai.com/api/docs/guides/embeddings).

## Connaissances et confidentialité

Le registre assemble le cadre public du monde, la biographie et l’objectif du personnage, sa fiche, les faits canoniques déjà connus et les connaissances explicitement préparées pour le scénario. Une entrée peut être commune, réservée à certains acteurs ou soumise à une compétence et à un métier. Les compétences utilisent leur valeur et leur plafond natifs pour calculer un seuil normalisé de 0 à 100 ; aucun score fantastique unique n’est imposé à tous les univers.

Le générateur de scénario reçoit le contrat de connaissances dans son appel existant. Des scénarios écrits à la main peuvent aussi déclarer `game.knowledge` ; un exemple figure dans `docs/examples/lot6_connaissances.json`. Les entrées sans visibilité reconnue sont écartées. Les seuils sont préparés avec le scénario : le texte d’une question ne peut pas les modifier.

```mermaid
flowchart TD
  Q["Question privée"] --> ACL["Faits autorisés pour ce personnage"]
  ACL --> Match["Recherche dans ces seuls faits"]
  Match --> Answer["Réponse privée avec preuves"]
  Answer --> Save["Sauvegarde du registre"]
  Answer --> Share{"Partager volontairement ?"}
  Share -->|Oui| Audience["Personnages à portée selon les positions connues"]
```

Le modèle n’est pas appelé pour décider si un joueur peut lire un secret. Une reformulation conserve les mêmes preuves et la même réponse pour un sujet donné, tant que les connaissances et la fiche n’ont pas changé. Une nouvelle enquête peut légitimement enrichir ces connaissances ; répéter la question ne crée pas de jet supplémentaire. Si le registre ne sait pas, il le dit.

Les questions et réponses ne sont pas ajoutées au journal commun ni au flux public. Le cache de répétition des commandes vérifie également la capacité propriétaire et le type de commande, avant de renvoyer une réponse déjà calculée. Les vues d’un autre joueur et la synchronisation publique les excluent. Le partage volontaire est une parole distincte, connue des destinataires concernés. Le moteur d’initiative reçoit les connaissances accessibles à son propre personnage. Le contexte documentaire des personnages exclut les biographies étrangères, les notes du MJ et les plans de campagne non explicitement rendus accessibles, **avant** calcul lexical et embeddings.

Cette protection ne transforme pas l’ensemble du MJ génératif en système invulnérable aux demandes contradictoires. Elle borne le registre de connaissances. Les actions secrètes qui déplacent des personnages, changent le monde ou risquent d’être vues par un observateur caché nécessitent encore une unification des positions, de la perception, des jets et de toutes les projections de scène. Le champ principal reste une déclaration de jeu publique ; l’onglet de connaissances ne permet pas d’y jouer en secret.

## Langue et présentation

Les consignes de langue s’appliquent aux rôles en jeu et aux tâches de préparation. Les réponses manifestement dans l’autre langue sont rejetées dans le mécanisme existant d’essais bornés et de reprise. Pour les nouvelles sessions, la narration est affichée après validation de la réponse complète ; les tokens bruts ne sont plus montrés avant ce contrôle. Cela conserve le délai de génération, sans permettre de retirer après coup une phrase déjà affichée dans la mauvaise langue.

Le récit supprime les annonces d’action redondantes et les doublons d’étiquettes « MJGM »/« MJMJ ». Les noms de personnages ont une couleur stable, les types de locuteurs sont distingués et le registre personnel porte une marque privée explicite.

## Vérifications et suites prioritaires

Les journaux détaillés et le décompte exact figurent dans `qa/artifacts/lot6/results.json` et dans le manifeste de l’archive. Les contrôles couvrent les règles et capacités du lot 5, les fournisseurs et clés, les connexions mémoire, les autorisations, les sauvegardes, le lancement, les initiatives, le registre privé et le DOM des interfaces. Une initiative IA est aussi exercée jusqu’à sa résolution et son éventuel jet, avec une réponse de modèle simulée.

Les fournisseurs sont simulés : aucun coût n’a été engagé et aucune partie longue avec votre modèle réel n’a été jouée ici. Les contrôles d’interface utilisent jsdom ; le rendu graphique sur votre Chromebook reste à éprouver. Les anciennes campagnes ne sont pas migrées dans cette livraison.

Prochaines priorités : (1) scènes et positions individuelles faisant autorité pour les actions discrètes et leurs témoins ; (2) enrichissement progressif du registre par les révélations réellement jouées, avec une meilleure recherche des synonymes ; (3) parties d’essai longues avec des modèles de tailles différentes pour régler l’initiative, les délais et les coûts ; (4) traduction des derniers panneaux techniques et amélioration des ouvertures à partir de ces parties d’essai.
