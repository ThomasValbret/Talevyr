# Lot 7 — corrections du parcours réel

Base : archive livrée du lot 6 / Graphwrite-RPG v297, reprise intégralement et vérifiée avant modification. Les mécanismes existants de fiches, compétences, capacités, mémoire, autorisations et sauvegarde sont conservés.

## Ce que montrait le retour de partie

Les blocages ne venaient pas uniquement du modèle. Plusieurs raccords entre interface, préparation et moteur étaient incorrects. Les tests précédents validaient des composants, mais ne traversaient pas suffisamment le parcours avec les vraies pages.

| Problème | Cause retrouvée | Correction |
|---|---|---|
| Code gérant invalide après une étape | Les opérations de préparation redemandaient le code alors qu’un accès opérateur valide était déjà transmis ; les réponses de salon masquent volontairement les codes. | Réutilisation de l’autorisation opérateur pour avancer, modifier les contrôles et récupérer un fournisseur. Le code reste utilisable pour l’accès initial. |
| Clé et nom de variable confondus en dépannage | Le formulaire de reprise utilisait encore des champs bruts, distincts du composant de connexion. Son rendu était renouvelé par le suivi du carnet. | Même sélection de connexion et de modèles que la configuration initiale ; endpoint officiel automatique ; formulaire stable pendant les actualisations ; blocage des doubles relances. |
| Vote imposé malgré les cases décochées | Une partie commençait toujours par `world_vote`. Une liste vide pouvait aussi reprendre les catégories du scénario. | Activation explicite des votes, aucune phase de vote par défaut ; bouton de désactivation dans le carnet. |
| Vote sans effet sur la préparation | Un bulletin était enregistré sans appliquer la décision ni terminer l’étape. | À participation complète des sièges humains attendus, dépouillement stable et passage à l’étape suivante. Les règles, fiches et tâches de préparation sont reconstruites avant l’édition des personnages. |
| Fiche prête seulement après fermeture/réouverture | Le suivi périodique ne fonctionnait qu’une fois la partie commencée. | Actualisation du salon toutes les trois secondes pendant la préparation, avec conservation des brouillons. |
| Actions libres ciblées refusées | La légalité était vérifiée contre `freeform`, même lorsque le texte décrivait une attaque. Les champs de cible n’étaient pas transmis au jugement de clarté. | Raccord intention/action des règles, reconnaissance de gestes français supplémentaires, correspondance des noms présents, cible explicite prise en compte. Aucun choix arbitraire entre plusieurs cibles. |
| Jets humains invisibles ou automatiques | Certains chemins résolvaient immédiatement une action reconnue. Des jets libres antérieurs pouvaient être consommés automatiquement. | Demande de jet pour les actions et réactions humaines incertaines, attente du clic, nouveau résultat serveur, protection contre double clic et identifiant de demande périmé. |
| « Tour fini » sans effet sur le blocage | La clarification et les jets en attente n’étaient pas retirés. | Retrait explicite de la tentative du joueur, sans conséquence, puis passage de main. |
| Récit minuscule | Une ancienne règle CSS limitait la table à 1180 px ; seules huit entrées étaient rendues ; les aides prenaient la place du récit. | Largeur disponible utilisée, 100 entrées, récit défilant agrandi, saisie compacte, aides en panneau repliable, plateau distinct, absence de masquage des boutons par le bas de la carte. |
| Compagnons trop rapides | Le délai démarrait avant la génération. Une réponse lente pouvait consommer tout le délai de lecture. | Délai après génération, de 45 à 120 secondes selon la longueur ; une initiative à la fois en scène libre. |
| PNJ répétant une phrase sans rapport | Une réponse de secours attribuait toujours au personnage « Alors prouvez-le ici, maintenant ». | Si la production de la réplique échoue, message de service explicite, aucune parole fictive ni propagation de rumeur attribuée à cette réponse. |
| Débuts répétitifs | Les options automatiques existaient après un enregistrement de contenu, mais pas au chargement initial ; le premier pack était sélectionné. Des impulsions génériques de pression s’ajoutaient à l’ouverture et aux actions. | Options automatiques dès le chargement ; suppression des impulsions génériques par défaut ; préparation et consignes adaptées au type d’ouverture. |
| Anglais et jargon dans le journal | La projection de scène affichait les champs de mise en scène interne : rumeurs, crédibilité, rythmes, sources de fournisseur. | Cadre de scène centré sur lieu, présences, continuité et récit ; masquage des sources techniques ; notation française des jets et principales erreurs d’action traduites. |

Un échec précis de GPT-4o ne peut pas être diagnostiqué rétrospectivement sans la réponse d’erreur du fournisseur. Le budget par défaut du plan de scénario passe de 1200 à 3200 tokens, pour réduire les JSON incomplets face au schéma demandé. Le système de budget global reste appliqué. La reprise permet désormais de sélectionner une connexion et un autre modèle sans recréer la partie.

## Circulation d’une déclaration

```mermaid
flowchart TD
  A[Texte du joueur] --> B{Intention comprise ?}
  B -->|Non| C[Précision demandée]
  C --> A
  C --> D[Retrait volontaire]
  B -->|Oui| E{Résultat incertain ?}
  E -->|Non| F[Réponse sans jet]
  E -->|Oui| G[Demande sur le plateau]
  G -->|Clic du joueur| H[Jet serveur et résolution]
  G -->|Tour fini| D
  H --> I[Conséquences persistées]
  I --> J[Récit et temps de lecture]
```

Le plateau ne constitue pas un second moteur de règles. Il utilise les demandes du moteur existant, les caractéristiques de la fiche et les commandes autorisées. La validation d’une action reste indépendante de l’animation et du son.

## Validation apportée

289 tests réussis : 241 en Python et 48 en JavaScript. Les résultats et journaux sont fournis dans `qa/artifacts/lot7/`.

Les nouveaux essais reprennent les phrases du journal, dont l’approche discrète suivie d’une attaque et l’observation suivie d’une tentative de saisir la sauvegarde. Ils vérifient l’absence de jet et de conséquence avant le clic, puis une résolution unique. Ils couvrent aussi les cibles explicites après clarification, l’abandon, les réactions, les anciens jets libres, les demandes périmées, les codes masqués, les votes désactivés ou terminés, la récupération du fournisseur et le temps de lecture après un appel lent.

`qa/test_lot7_http_ui.cjs` lance une instance HTTP avec une base temporaire, charge le vrai HTML et ses scripts différés, rejoint un siège, confirme la fiche, ouvre la partie depuis le manager, déclare une attaque et lance les dés depuis le plateau. Les requêtes HTTP et le moteur sont réels ; le mode MJ humain évite toute dépendance à un fournisseur payant. jsdom vérifie les interactions, pas la géométrie d’un navigateur graphique.

Les suites antérieures conservées contrôlent notamment les autorisations, les sauvegardes, les cinq familles de dés, les fiches et les trajectoires de personnages. Le test longitudinal a été adapté pour cliquer explicitement sur le premier jet humain demandé, conformément au nouveau comportement.

## Limites et suites prioritaires

1. **Essai graphique sur la machine de jeu.** Les proportions, petits écrans et le son doivent encore être confrontés à un navigateur graphique. L’environnement de travail n’a pas permis cet accès au serveur local.
2. **Parties avec un fournisseur réel.** Les consignes de concision, de continuité et de variété ont été corrigées, mais leur qualité demande des sessions réelles et une évaluation des réponses, pas seulement des tests de raccordement.
3. **Interprétation des intentions plus générale.** Les gestes signalés sont couverts ; les paraphrases, actions composées et cibles implicites restent un chantier. Le moteur conserve une clarification lorsqu’il ne peut identifier une cible sûrement.
4. **Oppositions sociales et actions secrètes entre joueurs.** Les défenses sociales restent calculées dans l’arbitrage existant ; les remplacer par des demandes visibles aux deux joueurs nécessite une gestion dédiée. La perception entre pièces et la discrétion ne sont pas intégralement arbitrées.
5. **Édition de campagnes déjà commencées.** Ce paquet est une installation complète destinée à une nouvelle partie. Il ne fournit pas de migration d’une sauvegarde du lot 6.

Les modules déterministes de conséquences, les fiches selon l’univers et la mémoire filtrée restent la base. La priorité suivante est l’observation de parties réelles et des choix du MJ, plutôt que l’ajout de nouveaux rôles IA par défaut.
