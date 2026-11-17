# Préparation ordinaire et conséquences jouables

## Périmètre et provenance

Base445596e1f4b8f2f60188aa1f8b259a68488679e3. Branche `codex/ordinary-preparation`, worktree lié `/opt/talevyr-worktrees/ordinary-preparation`. Contrat écrit avant correction dans `ORDINARY_PREPARATION_CONTRACT.md`. Aucun inventaire général relancé. Les nouveaux emplacements et versions figurent dans l'additif d'implantation et les preuves de cette unité.

Budget d'inférence supplémentaire **0 USD**. Fournisseur remplacé uniquement à `beta.provider_transport.send_once`, clé factice `SYNTHETIC-ORDINARY-`, unité de transport limitée à AF_UNIX avec IPAddressDeny=any. Les moteurs Docker restent sans clé et sans réseau. G2 n'a jamais été réessayée ; le registre historique17 reste exact, avec ses deux usages inconnus. Les montants SIM sont des valeurs de test, pas des dépenses fournisseur.

## Causes reproduites et corrections

1. Le plan acceptait `objective` mais ses conditions restaient seulement dans `providerScenarioPlan.raw`. La reproduction native sur445 échoue avec condition absente de la scène. Le nouveau contrat optionnel `completionRequirements` + `consequenceReferences` est validé avant toute mutation de scénario, puis installé et persisté au checkpoint scénario existant. Les références futures ne créent aucun fait matériel.
2. Une première partie réellement créée et jouée au navigateur après ce raccordement établit la réparation mais reste à0/5. Trois contrôles distincts avec jets natifs7/18/4 ne donnent que1/5. Cette partie, ses échecs et sa reprise sont conservés. Aucun dé, seuil ou état n'a été corrigé après coup.
3. Pour une nouvelle préparation qui le déclare explicitement, `completionMode: canonical_requirements` permet la clôture de cet objectif concret lors d'une résolution valide lorsque le monde actuel ET la version acquise par le personnage satisfont les critères. Aucun point de progression ajouté artificiellement. La prime de clôture existante reste2XP par PJ, une seule fois. Mode absent : fonctionnement historique horloge+conditions inchangé ; objectifs ouverts et anciens slots non migrés.
4. Le premier résumé d'une clôture libre conservait l'XP précédant la prime, alors que la fiche était correcte. Correction minimale : relire la progression après attribution de la prime avant de construire la réponse. Les anciens reçus ne sont pas réécrits.

## Contrat appliqué

Les sorties de préparation restent non fiables : listes de huit critères/références maximum, champs autorisés, identités stables uniques, références matérielles liées à chaque condition, identifiants de lieux réellement acceptés, périmètre de connaissance existant. Contradictions/duplications et références non définies refusées avant remplacement du cadre. La pertinence sémantique universelle du texte n'est pas prétendument prouvée : le lien objectif/condition est une proposition explicite, conservée avant jeu.

Cette tranche qualifie le mode généré, défaut du portail ; elle ne promet pas ce raccordement pour les enrichissements de bibliothèque. Les objectifs sans critères sont préservés. Les conditions ont une provenance et une empreinte d'entrée ; le changement d'un plan invalide seulement ses dépendants et ses critères propres. Une transition autorisée vers une nouvelle scène retire l'ancien contrat préparé, sans effacer les faits canoniques.

Les références acceptées parviennent au contexte MJ même avant existence du fait. Elles ne deviennent pas des connaissances de personnage. Une proposition portant la même identité dans un autre lieu est refusée. Les règles de résolution, de résultat partiel, d'audience et de validation matérielle restent nécessaires. Une tentative ou une prose de réussite ne suffisent pas.

Le mode concret exige à la fois le monde réel courant, le périmètre demandé et la version acquise par le personnage. Une croyance réparéeV1 ne clôture pas si le monde est désormais endommagéV2privée. Aucun contenu privé n'est révélé dans le refus générique. Ce mode n'est évalué que dans une résolution valide ; lecture, attente technique, reprise et export ne font pas avancer la fiction.

## Nature des preuves et des essais

- **Simulation de fournisseur** : propositions neuves de plan, distribution et ouverture ; identité des lieux copiée depuis le cadre réellement transmis. Ni plan17 ni distribution historique réutilisés. Les composants de bibliothèque et étapes déterministes initiaux sont identifiés comme tels. Aucune qualité narrative fournisseur réelle qualifiée.
- **Parcours produit** : création, préparation, ouverture, contributions et jets éventuels réellement saisis/cliqués dans Chromium, deux contextes authentifiés, bureau1280 et mobile390. Aucun appel correcteur à `/scene/reframe`, import de fiction ou écriture SQL métier. Comptes synthétiques, invitation, biographies confirmées et financement SIM configurés par les API normales ; ces étapes ne sont pas présentées comme toutes saisies au navigateur.
- **Témoins techniques séparés** : conditions, connaissances et hasard contrôlés dans les tests natifs. Ils ne remplacent pas le parcours de création. Les consommateurs historiques avec mêmes dés6+6 sont réutilisés et réexercés ; le nouveau parcours libre n'impose pas de jet absent des règles.
- **Régie** : états historiques réellement capturés, pas reconstruits depuis la branche courante. Accès narratif distinct des rôles organisateur/financeur/joueur. Exports privés uniquement.

## Échecs du harnais séparés

La première partie ne dépasse pas une sonde financière : le double n'avait pas de réponse de probe. L'issue incertaine SIM et sa réservation sont conservées, financement révoqué, aucune réémission aveugle. Une deuxième création normale distincte a ensuite exercé le vrai refus de lieu invalide ; réponse200 avec état récupérable, checkpoints monde/règles conservés. La correction de la seule fixture permet la reprise normale.

Autres corrections du harnais : attente d'ASGI prêt, identifiant de consentement distinct par partie, gestion du dialogue de sauvegarde, valeur native `declared_intent` au lieu d'un nom inventé, dépendance JS existante via NODE_PATH. Une sauvegarde déjà réussie a été réconciliée avec son identifiant, jamais doublée pour résoudre une réponse perdue.

Un ancien testv296 recharge main/db/engine et perturbe les fixtures lorsqu'il partage leur processus. En processus propre, ses12tests purs passent ; son attente anonyme428 échoue aussi sur la release825 (le refus actuel est401). Aucune assertion ni autorité affaiblie, aucune nouvelle exception ajoutée aux six fixturesv281. Un nouveau contrôle autorisé de transition native couvre le nettoyage des critères préparés. Premiers échecs et comparaisons sont conservés sous `qa/artifacts/vps/ordinary-preparation/`.

## Résultats observés

| Cas | Préparation et action | Conséquence et suite | Reprise et limites |
|---|---|---|---|
| Référence invalide | Lieu non accepté dans la première proposition du cas horloge | Refus récupérable avant remplacement ; monde/règles déjà validés conservés | Seule fixture corrigée, reprise par le bouton normal. |
| Première partie jouée, avant mode concret | Vanne au Val des pèlerins ; réparation puis contrôles7/18/4 | Réparation acquise, mais objectif1/5 ; aucun succès ou prime inventé | Vrai redémarrage/restauration et rejeu conservés comme preuve de la limite. |
| Nouveau parcours concret | Gué des cendres, `sluice-latch` ; plan accepté avant jeu ; Alice stabilise, Bob termine avec Nature=Action | Partiel→objectif ouvert ; réparé→objectif accompli, progression toujours0/5 ;2XP/PJ selon prime existante | Nouvelle branche après vraie reprise, mêmes faits/critères/identités/BIO ; même reçu sans second effet. Sourceea9 pour cette chaîne avant correction du résuméXP. |
| Témoin distinct final | Corridor des relais, `hoist-brake` ; création mobile, préparation SF et formulation différente | Réparation validée, objectif accompli,0/5 ; fiche ET résumé affichent2XP | Sourcefinalf377, sauvegarde visible au portailmobile puis redémarrage/restauration/rejeu sans duplication. |

Le choix Action/Parole est un vrai contrôle existant du joueur. Dans le premier cas joué, une formulation avec préambule a été classée comme parole en modeAuto et son effet matériel a été refusé ; la clarification explicite par ce contrôle, avec nouvelle contribution, fonctionne sans changer le scénario. L'ancien reçu est conservé. L'auto-classification et le libellé parfois mal adapté du refus restent une friction observée, pas un validateur affaibli.

Le libellé «Objectif accompli : effet matériel vérifié» est rendu à partir de la projection autorisée, sans afficher les conditions brutes. La clôture est une issue intermédiaire de la situation exercée ; aucun enchaînement automatique de toutes les scènes d'une campagne n'est annoncé. Le parcours de navigation et les reprises restent ceux du produit existant.

## Vérifications et consultation

Application finale qualifiée **f37706289a72e84f16e1ce20448d49dc63f8e239**. La chaîne principaleea9 est réutilisée pour son contenu inchangé ; le seul delta applicatif suivant actualise le résumé de progression après la prime. Le témoin final exerce ce delta, et71tests natifs groupés passent, dont contrats anciens de conséquences et préparation. Contrôles indépendants : A2, B5,12transitions pures et20tests du nouveau contrat/handlers ;28contrôles JS avec l'environnement existant. Les tests se recouvrent : ces nombres ne constituent pas un total de tests distincts. D en trois processus et les14contrôles du lot15 restent reliés à leurs versions dans `targeted-regressions.json`, sans prétendre les avoir tous rejoués à chaque commit documentaire.

Recette reproductible : `qa/ordinary_build_release.py SHA` → `ordinary_stage_setup.py SHA IMAGE --start-after-qualified-freeze` → `ordinary_recipe.py init` → `node qa/ordinary_browser.cjs create` → `ordinary_recipe.py configure` → `ordinary_recipe.py select-preparation sluice` → navigateur prepare/launch/text/save/restore. Les modes et cas sont explicites dans les scripts ; ne pas réinitialiser un stage déjà utilisé. Images construites hors réseau sur les dépendances qualifiées inchangées, archive Git contrôlée. Biographies et financementSIM utilisent les API normales, séparément des étapes browser.

Régie : trois instants réellement capturés (plan accepté, effet partiel, réparation/clôture), six exportsHTML/JSON protégés sous `/var/lib/talevyr-ordinary-preparation/stage/control/exports/ordinary-main/`. Accès organisatrice/financeuse et joueur refusé sur régie/détails/exports, six refus403 vérifiés, aucune génération à la consultation. Les droits narratifs ne sont pas élargis. Ces contrôles de régie sont API/export ; ils ne sont pas présentés comme une nouvelle qualification navigateur de tous ses panneaux.

Consultation privée de recette : `ssh -L 18440:127.0.0.1:18440 root@intelmusic.tech`, puis `https://localhost:18440` (certificat local de recette). Comptes exclusivement synthétiques dans le fichier privé `/var/lib/talevyr-ordinary-preparation/stage/control/qa-accounts.json`, non versionné. Aucun usage du compte personnel ou du code d'activation de Quentin. Les saisies sont pilotées par Codex ; pas de deux humains indépendants ni de qualification authentifiée extérieure.

Clôture du financement de test :22tentatives terminées explicitement SIM et une sonde SIM d'issue incertaine, toutes conservées. Montants du registre de test :13558750nUSD estimés connus et1674250nUSD réservés ; **aucune dépense réelle**. Quatre délégations synthétiques révoquées, transport et consommateur de recette arrêtés, portail de consultation maintenu. Registre17 inchangé :32tentatives réelles historiques+4SIM, deux usages inconnus et leurs réservations préservés. Aucune clé réelle nécessaire, aucune délégation réelle réactivée, aucun appel G2.

Prochaine priorité unique : rendre la distinction Action/Parole plus fiable et compréhensible avant traitement, notamment pour les formulations avec préambule. C'est la friction de jeu concrète observée ; ni benchmark de modèles ni qualité narrative générale acquise par cette simulation.

Les captures montrent aussi «Position de votre personnage : position inconnue» dans ces créations, tandis que le lieu de scène accepté est explicite. Aucun lieu de scène n'est substitué à cette donnée absente. Ce n'a pas bloqué la référence matérielle exercée ; cette passe ne qualifie ni la géographie générale ni le rétablissement de cette position manquante.

## Publication effective

PR[#26](https://github.com/ThomasValbret/Talevyr/pull/26) fusionnée normalement ; main fonctionnel **c22eb566b873c34e3eedd0a494f9c00e71b36685**. Application servie **f37706289a72e84f16e1ce20448d49dc63f8e239**, release `/opt/talevyr-beta-releases/f37706289a72e84f16e1ce20448d49dc63f8e239/`, image `sha256:f88a739252d790c6099dd668a53a5a332c99e5db54b16b62ec36f2e988090066`.178fichiers backend/web/deploy vérifiés contre les blobs Git, arbre applicatif identique à main.

Portail PID3416487 et consommateur3416489 démarrés17:41:22UTC, transport3416298 à17:41:19UTC ; identité au démarrage reliée aux PID et empreintes des modules concordantes. Deux moteurs sur cette image, sources applicatives/ressources concordantes, réseau none/rootfs lectureseule et sans clé fournisseur. Préflight strict des trois services passé avant réouverture. Aucun workflow ni webhook de publication automatique trouvé au contrôle de fusion.

Sauvegarde fraîche `/var/backups/talevyr/prompt13/sealed-20261117T174047Z-a16bf00f/` :37entrées au scellement, producteurs bêta suspendus ensemble, intégritéSQLiteok. Les six bases sauvegardées et leurs restaurations de contrôle sont intègres et égales sur toutes leurs lignes ; aucun remplacement des données actives. Les annexesWAL/SHM scellées restent transitoires et ne constituent pas une taille récupérable. Lancement antérieur conservé au chemin privé indiqué dans `publication.json`. Aucun retour automatique d'anciennes données, permissions ou finances.

Mesures locales de l'accueil tous250ms : sauvegarde **17:40:48.162→17:40:50.671UTC** (~2,509s), bascule **17:41:18.098→17:41:23.884UTC** (~5,786s), service réouvert entre ces fenêtres. Ce n'est pas une durée d'interruption Internet garantie. DNS/TLS publics réellement utilisés depuisVPS ; accueil/healthz/ressources concordants, `/api/beta/me` visiteur401 et ancien`/admin` absent404. Aucune observation authentifiée extérieure revendiquée.

Comptes, droits, participants, parties, sauvegardes et11sessions canoniques exacts avant/après ; registre financier bêta exact, aucune tentative ou délégation créée par la publication. Les parties et financements SIM restent exclusivement dans le stage séparé. Historique8000/PID235259, recette12/PID628222 et ancien8001/PID1269655 inchangés. Aucun nouveau marqueur d'erreur pertinent dans les journaux des trois services durant l'observation. Outillage actuel de publication réutilisé, pas l'installateur d'une ancienne archive.

Preuves expurgées : `publication.json`, `backup-verification.json`, `publication-journals.json`. Originaux protégés sous `/var/lib/talevyr-ordinary-preparation/publication/`. Commandes de contrôle reproductibles : `qa/ordinary_publication_proof.py`, `qa/ordinary_release_attestation.py`. Les commits documentaires ultérieurs n'imposent aucun redéploiement. Budget réel supplémentaire final : **0USD** ; réservations historiques et sonde SIM incertaine conservées.
