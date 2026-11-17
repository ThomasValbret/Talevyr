# Contributions fidèles à l’intention du joueur

Base `dfc447325e6edc34c045ba2b62c132620dd550a2`, branche `codex/faithful-intentions`, worktree lié `/opt/talevyr-worktrees/faithful-intentions`. Contrat écrit avant correction : `FAITHFUL_INTENTIONS_CONTRACT.md`. Cette unité est à **0 USD** ; les fournisseurs sont simulés uniquement à la frontière de transport. Aucun appel G2, aucune délégation réelle réactivée, aucun usage du compte ou de l’activation personnels de Quentin.

## Défauts établis

Le vrai client bêta utilisait `table-contributions.js`, qui dupliquait la déduction de `table.js`. Le préambule court avant une virgule était interprété comme un destinataire/vocatif, sauf verbe d’une courte liste. Le texte historique « Avec les précautions expliquées sur place, je reprends le joint… » devenait une parole ; sans préambule, il devenait une tentative. Les deux blobs de base et la première reproduction sont conservés dans `ui-before.json` et `faithful_ui_baseline.cjs`. Cette preuve de fonctions/DOM est distinguée de la recette authentifiée.

Le sélecteur existant et Auto aboutissaient seulement à `expressionClass` : leur origine n’était plus attestable à la réception durable. Le client envoie maintenant le mode demandé, sans refaire un classement sémantique. Une fonction serveur commune produit la décision enregistrée dans la contribution avant tout dispatch. Le moteur utilise ce même contrat et conserve l’interprétation dans le reçu natif. Une préférence ne donne aucune autorité sur les effets.

La vérification spatiale des captures ordinary montre une position PJ réellement absente ; `view.locations.playerLocation=null` était honnête. Le normaliseur supprimait également une éventuelle `currentLocation` source. Le validateur matériel acceptait une proposition avec acteur absent ou ailleurs, et `state_changes` complétait les positions inconnues de tout le groupe depuis la scène. Ces premiers témoins sont dans `positions-before.json`.

## Corrections bornées

Le sélecteur Auto/Action/Parole existant est visible en saisie libre, sur bureau et mobile. Il est désactivé pour la question privée, qui garde sa voie de connaissances. Texte intégral, mode demandé, origine explicite/automatique, classe proposée/retenue, question éventuelle et extraits de paroles/tentative sont conservés. Une seule contribution peut contenir paroles et tentative ; elle n’est pas éclatée en commandes.

Action signifie une tentative, pas un jet ni une réussite. Parole ne supprime pas l’opposition sociale : son destinataire explicitement choisi reste aussi la cible de l’arbitrage pertinent. Les questions, citations seules, réussites rapportées et projets conditionnels ne deviennent pas des réparations accomplies. La relecture a ajouté quatre témoins précis : question sociale, citation choisie comme Action, portée de « demain » après « puis », condition « Si tu… ». Les échecs initiaux du classificateur sont conservés ; ils ne sont pas présentés comme des effets canoniques erronés effectivement joués.

Une ambiguïté matérielle est reçue en attente de précision, sans commande moteur ni réservation. Le bouton existant de reprise crée un successeur explicitement lié, après relecture, et conserve l’original. L’identifiant rejoué retrouve le même reçu ; un contenu différent provoque un conflit. Les demandes engagées ou incertaines ne sont pas reformulées ni renvoyées automatiquement. Les précisions occupent la capacité bornée de réception ; leur remplacement échange un emplacement sous transaction courte.

Les nouvelles ouvertures fournisseur demandent des positions structurées pour les PJ humains/IA, sur les lieux acceptés. Validation complète avant texte/checkpoint, puis événement/fait de position avec provenance et audience existantes. Aucun « vous » narratif n’est transformé en position, aucun défaut de scène ne place les acteurs. Une ouverture invalide conserve les checkpoints indépendants. Les positions séparées ne sont pas une permission de les publier dans la prose ou le contexte d’un autre personnage ; la liste globale des positions privées a été retirée du contexte de dialogue PNJ.

Une déclaration ne modifie plus à elle seule le lieu canonique de la scène. Les arrivées passent toujours par le validateur natif. L’effet matériel local exige une position établie au lieu de la proposition ; absence/éloignement donnent un message sans lieu privé ni effet annoncé. Un transfert local n’attribue plus une position à un témoin inconnu. Les attaques/pouvoirs et règles de portée distinctes ne sont pas remplacés par ce contrôle matériel ; aucun pouvoir de réparation à distance n’est inventé.

## Qualification et limites

Les tests utilisent des bases et identités isolées avant import. Les témoins techniques historiques world/ordinary ont maintenant une position explicite de l’acteur initialisé ; leurs assertions de canon, progression, XP, condition et autorité restent inchangées. La fixture d’ouverture D suit le nouveau contrat, sans modifier les assertions de checkpoints ou d’incertitude.

Les régressions ciblent le corpus, les reçus et remplacements, les commandes natives, la présence, la préparation/conséquence, les gardes A/B/D, les connaissances15, les transitions13.1 et la réception16/17, plus les contrôles web/F. Commande reproductible : `/opt/talevyr-beta-env/bin/python qa/faithful_regressions.py`. Les six exceptions v281 restent une limite de base ; aucun nouvel échec n’y est ajouté.

Cette heuristique déterministe n’est pas une compréhension universelle du français. Le joueur dispose du choix existant et de la précision explicite ; aucune confirmation systématique des tentatives claires n’est imposée. Les anciens reçus sans mode restent d’origine non attestée. Les anciennes campagnes ne sont pas repositionnées rétroactivement.

Le protocole de positions est qualifié sur l’ouverture fournisseur AIGM. Les modes locaux/human_gm qui n’empruntent pas ce chemin peuvent encore laisser une position inconnue : ils ne reçoivent aucun placement automatique ni exception à la garde matérielle. Une ouverture structurée valide ne constitue pas une preuve que tout fournisseur réel émettra spontanément un scénario cohérent. La qualité du MJ autonome et la vérification fournisseur supplémentaire du dernier cache restent non acquises.

## Épisode et publication

L’épisode est enregistré dans `qa/artifacts/vps/faithful-intentions/acceptance.json`, avec six captures PNG. Partie synthétique225a, espace9aa3, deux comptes et deux contextes Chromium distincts. Création, préparation et ouverture cliquées dans le portail ; contributions et précision réellement saisies au navigateur, largeurs1280/390. Comptes, appartenances, biographies et consentements de financement factices ont été préparés par API normale, pas présentés comme des saisies navigateur. Aucun correctif opérateur de scénario ni SQL métier.

La paire de base « outils fournis » conserve le contraste parole/sans effet puis tentative/état partiel. La paire historique EXACTE a aussi été saisie sur f377 : préambule/parole et phase utterance, sans préambule/tentative mais réponse technique non confirmée. L’ancien état partiel préexistait ; aucun succès matériel nouveau n’est revendiqué pour cette deuxième paire.

| Contribution réellement saisie | Décision et suite |
|---|---|
| Alice : « Je pourrais reprendre le joint. » | Reçue, précision demandée ; aucun dispatch ni tentative financière. Original conservé. |
| Alice précise en Parole qu’elle demande d’abord un avis | Successeur lié par `supersedes`, traité comme parole ; aucune réparation déduite. |
| Alice : préambule historique exact, Auto | Tentative reconnue ; réponse SIM et validateur natif établissent `partially_repaired`, accès fermé, objectif encore actif. |
| Bob : parole en mobile pendant la barrière fournisseur d’Alice | Reçu durable en 52 ms avant libération ; accusé d’Alice en 74 ms. Résultats1,683s/2,552s depuis dépôt, résolution sérialisée. Ce ne sont pas des mesures de latence d’un fournisseur réel. |
| Bob : paroles sur la cale, puis reprise du joint et vérification | Une intention principale, texte entier ; `repaired`, accès ouvert, objectif accompli selon le contratordinary accepté avant jeu, progression 0, prime native 2 XP, aucun jet artificiel. |

Les deux PJ ont une position canonique établie à Marche du Nord, identique dans `view.locations` et le HUD. Le témoin ailleurs/inconnu est séparé : vrais handlers natifs et autorité, effet refusé, aucune mutation du matériel ou du lieu de scène ; il n’est pas annoncé comme une deuxième campagne Docker jouée au navigateur.

Sauvegarde cliquée au navigateur, disparition effective des processus portail/transport/consommateur et changement de PID moteur, puis restauration normale sur une nouvelle branche482b. Faits, positions, biographies et registre financier conservés ; le même identifiant de contribution retrouve le même reçu sur sa branche historique, sans seconde conséquence. La régie autorisée montre deux instants réellement capturés, la réception/mode/interprétation et le lien de succession, puis quatre exports HTML/JSON. Six accès directs joueur/organisateur aux données/exports sont refusés403. Consultation et exports sans génération ni changement financier.

Dernier défaut constaté dans les preuves : l’extrait diagnostique `spokenText` d’une contribution mixte sans guillemets englobait aussi l’action suivante. Le correctif491d limite cet extrait à la clause rapportée ; classe, intention, règles et conséquences inchangées. Le vieux reçu reste intact. Le texte joué exact et d’autres formulations sont vérifiés dans 52 tests ciblés, sans rejouer une campagne pour modifier son histoire.

Jeu qualifié sur3bfc237 ; delta de régie24bf465 qualifié par 21 tests serveur et 25 JS ; candidat final `491d25f0ed4b4ef6f5a2d8b6bdb6b65d5404a37c` qualifié par52tests ciblés et démarré sur les mêmes données restaurées. État canonique et registre financier strictement identiques avant/après cette dernière mise à jour ; régie finale relue dans Chromium. Le groupe précédent sur3bfc couvre 127 tests natifs,87 de réception/autorité, A2, B5, D en trois processus,72 JS. Ces ensembles se recouvrent, ce n’est pas un total de tests uniques. Origines des modules, image figée, empreintes et commandes figurent dans les preuves.

Les 16 tentatives du stage sont toutes marquées simulation, sans transport réel. Tous les financements factices sont révoqués ; fournisseur et consommateur de cette recette arrêtés, portail de consultation conservé. Les 36 lignes historiques17, leurs deux réservations inconnues, ainsi que la sonde SIM incertaineordinary et sa réservation de 1 674 250 nUSD sont inchangées. Aucune dépense de cette unité ne leur est substituée. G2 non réessayée.

L’échec initial de permissions du wrapper QA a empêché tout transport et laissé le compteur à 0 ; seule la permission du dossier de cet outillage isolé a été corrigée avant réconciliation explicite. Une erreur d’horodatage du collecteur et une requête de contrôle dirigée par erreur vers la base control plutôt que finance sont des défauts de harnais, sans mutation fictionnelle ni nouvelle inférence. Les premiers échecs restent disponibles, sans ajout aux exceptions v281. Aucune observation extérieure authentifiée n’est revendiquée à partir d’un navigateur exécuté sur le VPS. Les opérations de préparation des comptes/financements synthétiques par API sont séparées des saisies réelles de jeu dans Chromium. Les historiques de production8000,8001 et recette12 restent hors modification.


## Publication bêta vérifiée

PR [#28](https://github.com/ThomasValbret/Talevyr/pull/28) fusionnée normalement ; main d’intégration `cdff81b3731f96e27ea0de1d38f1056efb39a0e7`, contenu applicatif identique au candidat final. Bêta publiée sur **https://talevyr.intelmusic.tech**, application **491d25f0ed4b4ef6f5a2d8b6bdb6b65d5404a37c**, release `/opt/talevyr-beta-releases/491d25f0ed4b4ef6f5a2d8b6bdb6b65d5404a37c/`, image `sha256:6971ec609c44e1a680b3ed6969174f91d9d9fdbe1047a64275e6a5a414134f67`. Les commits documentaires ultérieurs ne changent pas cette application.

Portail PID3709306, transport3708111, consommateur3709311, deux moteurs sur l’image approuvée : identité au démarrage, origines/empreintes des modules et ressources contrôlées. Préflight strict passé sous maintenance avant réouverture, puis rejoué après publication. Aucun déploiement automatique, workflow ou webhook trouvé ; aucune protection contournée. Le compte personnel de Quentin et son activation n’ont pas été utilisés.

Sauvegarde fraîche scellée `/var/backups/talevyr/prompt13/sealed-20261117T201450Z-80dc3718/`. Six bases restaurées séparément pour contrôle, intégrité et toutes lignes concordantes. Aucune restauration sur les données actives. Lancement précédent préservé dans `/var/backups/talevyr/prompt13/update-20261117T201509Z-e257ef36/`. Un éventuel retour devra conserver les données et engagements actuels ; il ne doit pas restaurer automatiquement d’anciens droits ou finances.

Avant/après : comptes, appartenances, participants, parties, sauvegardes, onze sessions canoniques et registre financier bêta identiques. La migration ajoute seulement la colonne de diagnostic des contributions ; les colonnes préexistantes sont comparées par leur nom. Les réservations historiques et la sonde SIM restent également exactes. Aucun nouveau marqueur d’erreur pertinent dans les journaux de la fenêtre, messages bruts non publiés. Services8000,8001 et recette12 préservés.

Observation locale tous250ms : sauvegarde20:14:51.143→20:14:54.157UTC, environ3,014s ; bascule20:15:10.229→20:15:16.263UTC, environ6,035s, service disponible entre les deux fenêtres. Ces mesures ne garantissent pas une durée d’indisponibilité Internet. Le nom public réel et TLS vérifié ont servi l’accueil, healthz et les ressources exactes ; visiteur`/api/beta/me`401 et ancien`/admin`404. Aucun parcours authentifié depuis un client extérieur au VPS revendiqué.

Preuves : `publication.json`, `backup-verification.json`, `publication-journals.json`, originaux protégés sous `/var/lib/talevyr-faithful-intentions/publication/`. Commandes de contrôle : `qa/faithful_publication_proof.py before|after`, `qa/faithful_release_attestation.py SHA` depuis ce worktree Git, `qa/faithful_availability.py` pour la mesure locale. Préflight lancé depuis la release figée. Une première invocation de l’attestation depuis l’archive sans Git a échoué avant écriture de preuve ; reprise depuis le worktree identifié, sans redémarrage supplémentaire ni modification de la release.

La recette synthétique reste consultable sur le portail loopback18441 et ses exports privés, transports de recette arrêtés et consentements SIM révoqués. Aucun nouvel accès général n’a été créé. Les seuls utilisateurs habilités MJ/audit peuvent lire la régie ; organisation et financement ne l’accordent pas. **Dépense réelle supplémentaire finale :0USD.**

## Prochaine priorité unique

Revenir à une recette intégrée du MJ autonome lorsque les conditions de transport et de budget seront explicitement autorisées, en conservant l’interdiction actuelle de réessayerG2. Il reste à mesurer si un fournisseur réel produit et suit correctement présences, intentions et conséquences ; ces preuves déterministes ne qualifient pas sa qualité narrative générale.
