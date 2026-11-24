# Audit du MJ, de la préparation et des rôles IA — lot 5

Audit du code local du lot 4 et de ses raccords dans le lot 5, 1er novembre 2026. Le périmètre porte sur la création du monde/scénario, la préparation, les personnages, le déroulement des actions et les appels aux modèles. Il ne s’agit pas d’un benchmark de qualité littéraire auprès d’un fournisseur réel.

## Conclusion principale

Le projet possédait déjà beaucoup des mécanismes recherchés : génération structurée du monde, scénario à fronts et révélations, relations entre personnages, objectifs privés, évolution fondée sur les événements, contrôle des connaissances et arbitrage narratif adaptable. Le manque principal concernait leur raccord à une fiche mécanique commune et validée.

Il aurait été contre-productif de créer un deuxième MJ ou un deuxième moteur de scénario. Le lot 5 ajoute un compilateur de fiches et un service de session limité, puis raccorde ces données aux mécanismes existants. Le calcul des statistiques et la validation ne nécessitent aucun nouvel appel LLM.

## Architecture réellement parcourue

```mermaid
flowchart TD
    P[Paramètres de partie] --> W[World Studio]
    W --> S[Campaign Studio]
    P --> R[Contrat de règles]
    W --> C[Catalogue des personnages]
    S --> C
    R --> C
    C --> F[Fiches PJ et PNJ]
    F --> L[Salon et validation]
    S --> G[Préparation du scénario]
    L --> G
    G --> M[MJ et acteurs IA]
    F --> J[Actions et jets]
    M --> J
    J --> A[Arbitrage narratif]
    A --> E[Événements canoniques]
    E --> V[Connaissances et vues privées]
    E --> B[Sauvegarde et évolution]
    V --> M
    B --> F
```

Le diagramme représente les dépendances fonctionnelles. Il ne signifie pas qu’un modèle différent s’exécute pour chaque bloc, ni que chaque flèche correspond à un appel réseau. Les fiches sont construites après le socle local du scénario ; l’enrichissement éventuel par modèle reçoit ensuite la composition mécanique du groupe.

## Inventaire critique

| Module ou mécanisme existant | Ce qui fonctionne déjà | Diagnostic et décision du lot 5 |
| --- | --- | --- |
| `world_studio.py` | Monde reproductible à partir d’une graine : époque, genre, technologie, magie, factions, régions, histoire, invariants, interdits, documents et options de personnages | **Utile, fonctionnel.** Réutilisé comme source du catalogue et du contexte. Ses tests de cohérence sont des structures et règles locales, pas un lecteur omniscient du texte généré. |
| `campaign_studio.py` | Accroche visible, vérité cachée, fronts, révélations, routes, scènes, contingences, liens et histoire des personnages | **Utile, fonctionnel.** Conserve l’architecture scénaristique et les portes de sortie après un échec. Les fiches numériques ne sont pas son ancienne responsabilité. |
| `launch_game_generation.py` | Paramètres minimaux vers monde et scénario ; spécialisation par genre ; recommandation de règles ; intégration du groupe | **Utile, raccord initial partiel.** L’ancienne intégration distribuait surtout des pistes et ajustait la pression. Son objet `partyIntegration` reçoit maintenant les capacités réellement présentes. |
| Préparation dans `engine.py` | Matérialisation du scénario, plan de génération, ouvertures, fronts et kits de moments ; tâches et reprise en cas d’échec de fournisseur | **Utile, fonctionnel mais très centralisé.** Conservée. Les tâches affichées ne sont pas toutes des générations LLM : voir distinction ci-dessous. |
| `director_stack.py`, plans IA et routage | Huit rôles logiques, fournisseurs par rôle, un modèle pour plusieurs rôles, répartition déterministe, substitutions humaines et indications de coût | **Utile.** Compatible avec petits modèles et Ollama pour les tâches simples. `activePipeline` est un descripteur ; il ne prouve pas que tous les rôles sont appelés à chaque tour. |
| `characters.py`, profils de règles | Identités, portraits, archétypes, espèces et anciennes fiches, avec valeurs dépendant de la famille de règles | **Utile mais insuffisamment relié.** Le générateur historique reste pour l’identité et les relations ; sa fiche finale passe maintenant par `character_rules.py`. Les anciens constructeurs de colonnes subsistent comme dette technique. |
| `character_development.py`, `character_evolution.py` | Relations et trajectoires issues de faits canoniques, objectifs et adaptations de comportement | **Utile, distinct de la progression chiffrée.** Conservé. Le lot 5 raccorde séparément les niveaux déjà gagnés aux statistiques ; il ne confond pas évolution psychologique et bonus de combat. |
| `rule_systems.py`, `rules_profiles.py` | Contrats d’action, familles de dés, doctrines de genre, propositions et résolutions | **Utile, fonctionnel.** Les nouveaux résultats sont fournis dans l’unité native : pourcentage, nombre de dés ou modificateur. Les doctrines restent distinctes d’un simple changement de dé. |
| `runtime_kernel.py`, effets et budgets | Projection canonique, actions légales, coûts de tour, ressources, effets | **Utile, conservé.** La fiche ne remplace pas le contrôle de légalité. Certaines représentations de santé et de ressources restent parallèles et devront être réunies. |
| Arbitrage narratif et réponse MJ | Le MJ peut accepter, ajuster ou écarter une proposition selon la politique ; conséquences enregistrées | **Utile, fonctionnel.** Aucun verrou « mauvais dé = fin de partie » ajouté. Les nombres viennent du moteur, l’interprétation narrative garde sa souplesse. |
| Mémoire, historique et projections de connaissances | Événements canoniques, contexte par acteur, indexation textuelle ou vectorielle, secrets filtrés | **Utile et prioritaire.** Les nouveaux objets internes sont exclus des vues publiques. La biographie IA reçoit seulement le contexte utile à son propriétaire. |
| `character_assets.py`, sauvegardes | Export de groupes, chargement et sauvegarde de la session | **Utile, format ancien à compléter.** Groupes fournis convertis, validation à l’import, conservation des fiches et instantanés de règles personnalisées. |
| Graphes internes et tableaux descriptifs | Visualisation des dépendances, prompts, budgets et intentions de routage | **Utiles au diagnostic, partiellement descriptifs.** À conserver comme outils de développement ; ils ne doivent pas être présentés comme preuve de modules IA autonomes réellement exécutés. |

## Ce que font les huit rôles IA

| Rôle | Chemin effectif observé | Intérêt et coût |
| --- | --- | --- |
| `world_foundry` | Prompt et configuration présents ; création du monde du parcours de lancement réalisée d’abord par `generate_world_frame` et les projections locales | Utile comme spécialisation de préparation. Le rendre systématiquement distant ajouterait du coût sans remplacer les invariants locaux. La tâche `world_context` n’est pas, à elle seule, un appel de création de monde au fournisseur. |
| `campaign_architect` | Appel réel possible dans `_apply_provider_scenario_plan_branch`, avec normalisation de sa réponse et repli sur le plan local | Utile pour enrichir le scénario avant la table. Reçoit maintenant le groupe mécanique. À financer selon la qualité attendue, sans relancer à chaque action. |
| `rules_arbiter` | Contrat et résolution locaux ; rôle également utilisé par la clarification sémantique ; appel supplémentaire dans l’ancien parcours en couches | Utile pour interpréter une intention ambiguë. **Redondant s’il recalcule les nombres déjà déterminés.** Garder calcul, coûts et validation dans le moteur. |
| `perception_dispatcher` | Politique de diffusion et projections privées côté serveur ; contexte filtré par acteur | Indispensable. Un modèle bon marché peut aider à reformuler, mais ne doit pas décider seul qui reçoit un secret. Le rôle logique ne signifie pas un appel dédié systématique. |
| `npc_director` | Enrichissement de distribution avant partie dans `_apply_provider_npc_cast_branch`, puis chemins de dialogue et comportement des PNJ | Utile. Le lot 5 fournit les mécanismes propres à chaque acteur ; le modèle peut enrichir son rôle narratif sans écraser sa profession mécanique. |
| `companion_director` | Actions et réactions de PJ IA, prompts individuels, propositions de biographies du lot 4 | Utile et adapté à une attribution spécifique de modèle. Chaque acteur conserve son objectif privé et n’obtient pas les secrets des autres par sa fiche. Les demandes de capacité sont vérifiées côté serveur. |
| `narrator` | Prompt autonome disponible ; appel séparé dans `gmTurnPipeline=layered_legacy` | **Fonctionnel mais souvent redondant** avec `gm_presenter` sur une réponse courte. Peut redevenir utile pour une narration longue, un autre style ou une future voix, sans devoir être activé pour chaque jet. |
| `gm_presenter` | Appel d’ouverture et réponse directe du MJ par défaut ; peut appartenir à un parcours en couches | Rôle principal pour la qualité de la table. Reçoit les capacités, les conséquences mécaniques et les faits établis. Un seul appel direct évite souvent une chaîne de reformulations. |

Le parcours `layered_legacy` enchaîne arbitrage, narration puis présentation. Le parcours direct réduit ces étapes. Les tests d’autonomie des compagnons et d’évolution narrative vérifient que leur contexte est conservé sans ajout d’un appel dédié pour calculer leur comportement.

## Préparation : calcul local ou appel au modèle ?

`_ASYNC_PREPARATION_TASK_SPECS` contient six tâches. `world_context` et `rules_context` sont des projections de packs avec progression et points de contrôle. `scenario_plan`, `npc_and_cast` et `opening_frame` ont des branches capables de joindre un fournisseur si leur configuration le permet. `memory_seed` prépare la mémoire, avec indexation textuelle ou vectorielle selon le mode.

Les durées et pourcentages de ces tâches décrivent donc un orchestrateur de préparation hétérogène. Ils ne mesurent pas tous le travail d’une IA en train de rédiger. Les champs `nextBinding` décrivent notamment des raccords possibles ; leur présence ne suffit pas à conclure qu’un service est branché.

Le bon axe d’amélioration est d’afficher explicitement « compilation locale », « appel au modèle », « en attente » et « repli ». Il faut éviter d’ajouter des attentes artificielles pour donner l’impression d’une préparation plus profonde. Le lot 5 conserve cet orchestrateur et documente cette limite.

## Raccords mécaniques du lot 5

`character_rules.py` fournit le catalogue, les contraintes de distribution, les échelles, l’allocation, la validation et les effets bornés. `character_service.py` utilise les verrous et le stockage existants pour l’édition, les confirmations, la progression et les capacités. Il n’introduit ni nouvelle base de données ni second historique.

Le contrôle est appliqué à plusieurs frontières : création, import, sauvegarde de fiche, confirmation et ouverture. La proposition IA d’une capacité est aussi contrôlée avant dépense. Le jet demandé reste lié à sa formule, sa cible et ses seuils autorisés. Les modifications textuelles ne peuvent pas fabriquer une nouvelle compétence ou un bonus.

Le catalogue peut être fourni par le scénario avant le calcul des fiches. L’enrichissement LLM du scénario, effectué ensuite, doit utiliser cette distribution. Il ne peut pas transformer librement une nouvelle idée de métier en mécanique exécutable en cours de préparation. Cette séparation évite une dépendance circulaire entre scénario qui exige une classe et fiche qui change après le choix du joueur.

## Redondances et éléments à ne pas surévaluer

Les doublons les plus gênants ne sont pas les différents fournisseurs. Ce sont les représentations multiples des mêmes informations : statistiques historiques, `rulesSheet`, ressources de l’acteur, projection runtime et paramètres de dommages. Le lot 5 aligne les ressources de fiche sur celles de l’acteur, mais ne supprime pas toutes ces couches.

`engine.py` concentre encore orchestration, règles, projection, dialogue, sauvegarde et préparation dans un fichier très volumineux. Les profils, prompts et graphes ajoutent parfois une deuxième description d’un comportement dont l’implémentation reste dans ce fichier. Une description cohérente n’est pas une preuve d’exécution.

Aucun des huit rôles n’est intrinsèquement « inutile ». Le narrateur séparé et l’arbitre qui répète les calculs sont surtout des dépenses évitables dans le parcours courant. Les futurs raccords de génération de monde sont potentiellement utiles, mais doivent être distingués des traitements locaux qui fonctionnent déjà.

## Priorités après ce lot

1. **Éprouver la table complète avec de vrais modèles.** Même scénario court en SF et en fantastique, deux joueurs, un compagnon IA, un adversaire, interruption fournisseur et reprise. Mesurer incohérences, temps d’attente et coût par scène. Les tests actuels utilisent des doubles de fournisseurs et ne répondent pas à la question de la qualité d’un modèle particulier.
2. **Rendre l’état de préparation véridique et lisible.** Distinguer calcul local, génération distante, repli et validation. Conserver les contrôles de fiche et de présence comme source unique du droit d’ouvrir.
3. **Unifier progressivement les mécaniques.** Une représentation canonique des ressources, dégâts et effets ; des adaptateurs de règles explicites. Ajouter ensuite les capacités à effets multiples et les choix d’avancement, plutôt que des pouvoirs textuels sans conséquences vérifiables.
4. **Valider la cohérence du contenu généré.** Tester les besoins du scénario face au groupe, les interdits du monde et l’existence de plusieurs issues. L’injection de ces contraintes dans les prompts est maintenant en place, mais la qualité sémantique doit être évaluée sur des sorties réelles.
5. **Découper le moteur sans dupliquer les états.** Extraire préparation, exécution des acteurs, résolution et projections derrière des interfaces testées ; conserver un historique canonique et une politique de visibilité communs.
6. **Optimiser les appels après mesure.** Garder allocations, règles et filtrage en local ; affecter de petits modèles aux tâches courtes ; réserver les modèles plus coûteux à l’architecture scénaristique et aux moments narratifs où leur gain est constaté. La pluralité des fournisseurs reste un moyen pertinent de réduire les coûts.

Le speech-to-text et le text-to-speech s’inséreront ensuite sur les messages et événements existants. Les introduire avant de stabiliser la table, les permissions et la reprise compliquerait le diagnostic des défauts actuels.
