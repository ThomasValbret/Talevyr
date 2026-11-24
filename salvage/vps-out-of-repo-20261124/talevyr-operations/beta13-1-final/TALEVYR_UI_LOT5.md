# Talevyr — lot 5 : personnages mécaniques et raccord au MJ

Le lot 5 complète le lot 4. Le point d’entrée est [LIRE_D_ABORD_LOT5.md](LIRE_D_ABORD_LOT5.md). Il s’installe dans un nouveau dossier, sans outil de mise à jour ni ancienne sauvegarde.

## Ce qui est livré

### Des fiches qui participent au jeu

Les PJ humains, les PJ IA et les PNJ matérialisés, y compris les antagonistes, passent par le même moteur de construction et de validation. Chaque fiche possède des caractéristiques chiffrées, des compétences calculées, un atout de métier, une ou plusieurs capacités actives, des ressources et un niveau. Les professions, origines et termes de compétences viennent du monde et peuvent être précisés par le scénario.

Les cinq familles prises en charge sont d20, d100, réserve de d10, 2d6 et d6. Leurs calculs sont différents : modificateurs, pourcentages et nombres de dés ne sont pas interchangeables. Les propositions de jets, les jets automatiques, les jets demandés à un joueur et les oppositions sociales utilisent la fiche correspondante. Les cibles d100 et les seuils de réussite des réserves de dés survivent à la liaison entre demande de jet et résultat.

Le choix d’un genre n’est plus une simple modification de biographie : ingénierie et capteurs, réseaux et contacts, enquête professionnelle, arts du monde, savoirs interdits ou mécanique reçoivent un vocabulaire et des spécialisations adaptés. Un scénario peut préciser les noms des caractéristiques, les compétences de métier, les minimums, les équipements et les capacités. Les identifiants internes restent communs pour que les actions du moteur fonctionnent dans ces univers.

### Répartition et personnages imposés

L’hôte choisit un niveau initial entre 1 et 10 et l’un des trois modes : budget de points, hasard reproductible ou allocation de métier fixée. Le serveur vérifie le budget exact, les bornes, les pas, les minimums professionnels, les bonus et restrictions d’origine. Les modifications ne peuvent pas transformer une biographie en bonus mécanique.

L’option **Personnages imposés** verrouille la fiche et la biographie du joueur. Le nombre de fiches correspond aux sièges humains et IA prévus. Les exigences du scénario peuvent fixer un métier, une origine, des minimums, un nom, un lien public et un objectif privé. Une distribution impossible est refusée avec une explication. Les fiches humaines disponibles restent choisissables par les joueurs ; les emplacements IA sont affectés aux PJ IA.

Un groupe importé règle aussi le nombre de sièges dans l’interface. Les deux groupes fournis avec le jeu ont été reconstruits au format du lot 5. Les personas narratives dépourvues de statistiques peuvent encore être fournies : elles reçoivent une mécanique valide en conservant leur texte et leurs objectifs. Les anciennes fiches contenant des statistiques non validées sont refusées.

### Biographie, préparation et confidentialité

La biographie initiale situe le personnage dans le monde et le relie à l’accroche publique du scénario. Les propositions IA existantes reçoivent désormais la fiche mécanique, le cadre du monde et ses interdits. Le joueur garde la main sur la proposition choisie. Le dossier secret du MJ n’est pas envoyé à cette génération.

Le contrat de groupe existant (`preparedScenario.partyIntegration`) inclut maintenant les capacités réelles des PJ. Le planificateur du scénario reçoit cette information ainsi que la consigne de conserver des voies alternatives. Le directeur des PNJ et les prompts des acteurs disposent de leurs propres mécaniques. Les objectifs privés, le catalogue interne et les instantanés complets du monde restent exclus des projections publiques.

Les brouillons de fiche survivent au rafraîchissement du salon. Les mises à jour portent une révision pour éviter d’écraser une fiche modifiée ailleurs. Un changement retire « prêt » ; la fiche est vérifiée de nouveau avant la confirmation et avant l’ouverture. Une biographie non enregistrée empêche l’application d’un changement susceptible de la remplacer.

### Capacités, progression et sauvegardes

Une capacité dépense sa réserve à l’activation. Un seul effet peut attendre un jet ; il ne s’applique qu’à la compétence indiquée. Son bonus est borné par la famille de règles. Il est consommé lors de la résolution correspondante. Les PJ IA et PNJ peuvent demander une capacité dans leur choix d’action, mais le serveur refuse une capacité inconnue, incompatible ou non finançable. Une récupération réussie restitue un point de réserve dans la limite du maximum.

Le système d’XP existant est conservé. Lorsqu’il accorde un niveau, les statistiques sont recalculées en préservant l’allocation antérieure, la biographie, l’équipement et les ressources dépensées. La croissance ajoutée est automatique et plafonnée au niveau 10. Le choix manuel de nouveaux talents à chaque niveau reste à développer.

Les sauvegardes conservent les catalogues, contraintes, distributions, réserves et capacités en attente. Les instantanés des packs évitent de perdre un jeu de règles personnalisé lors du chargement. Les personnages natifs importés conservent niveau, allocation, équipement, réserves et biographie lorsque le monde, la famille de dés et les exigences du scénario sont compatibles.

## Validation

**231 tests ciblés réussis : 196 Python et 35 JavaScript.** Les journaux sont dans `qa/artifacts/lot5/`. Ce total couvre les suites sélectionnées, pas la totalité des tests historiques du dépôt.

| Ensemble | Tests |
| --- | ---: |
| Modèles de personnages : six contextes × cinq familles, contraintes, capacités | 44 |
| Intégration lot 5 : API, jets demandés, imports, sauvegarde, confidentialité | 23 |
| Salon et biographies lot 4 | 13 |
| Préparation, démarrage et reprise du gestionnaire | 16 |
| Fournisseurs, connexions et embeddings | 23 |
| Autorité de session, idempotence et présentation v277/v297 | 20 |
| Identité, autonomie et évolution narrative v280/v283 | 20 |
| Fondations de règles et doctrines de genre v287/v290 | 23 |
| Lanceurs Linux/Tkinter/navigateur | 14 |
| Interface : campagne, table, fournisseurs, bios et fiches | 35 |

La suite v277 a conservé ses assertions de permissions, reprise et idempotence ; ses personnages importés ont été remplacés par des fiches natives valides. Les autres suites de comportement narratif ont pu rester inchangées : leur identité textuelle est conservée par la compilation.

Les appels aux modèles sont simulés. Aucun test payant n’a été lancé. Les tests d’interface utilisent les scripts réels, jsdom ou les fonctions d’orchestration : ils vérifient les événements, les états, les contrôles et les erreurs, mais ne remplacent pas une inspection visuelle dans Chrome. L’installation de dépendances depuis Internet et les performances sur le Chromebook ne sont pas certifiées par ces tests.

Pour reproduire les vérifications : environnement JDR installé, `pytest` et `httpx` disponibles pour les tests Python, Node.js avec `jsdom` pour les tests d’interface, puis `python3 qa/run_lot5_checks.py`. Les suites Python s’exécutent séparément car des modules historiques capturent le chemin de base à l’import.

## Limites explicites

Le moteur fournit des gabarits Talevyr ; il ne reproduit pas l’intégralité des règles d’un jeu commercial. Les capacités actives de ce lot ajoutent un bonus borné au prochain jet associé. Elles ne constituent pas encore un interpréteur général de sorts, dégâts de zone, durées et effets arbitraires. Les métiers structurés peuvent être fournis par un scénario ; un nouveau catalogue mécanique n’est pas inventé puis exécuté librement par le LLM.

La cohérence mécanique est vérifiée par le serveur. La cohérence littéraire s’appuie sur le contexte et les consignes des modèles ; elle ne bénéficie pas d’une preuve automatique. Le MJ conserve son arbitrage narratif et la possibilité d’adapter une conséquence dans les limites déjà prévues.

Le jeu conserve encore des représentations historiques de la santé, des effets et du runtime. Ce lot n’unifie pas tout ce socle. La coordination du salon reste conçue pour le serveur local à un processus du lanceur. Une campagne longue et un déploiement à plusieurs processus demandent des validations supplémentaires.
