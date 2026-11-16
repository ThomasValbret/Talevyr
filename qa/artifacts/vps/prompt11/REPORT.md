# Prompt 11 — expérience réelle examinable, régie et coûts

## Provenance et verdict

Livraison fonctionnelle sur `codex/prompt11-regie-2026-11-16`, base main `29d9b2599f909d7faf4352788510b579af6c112c`. SHA applicatif final qualifié `bca14dd67ddf005d869450256d38ab94412a982a`; les commits de rapport suivants ne modifient pas l’application. Régie, exports, quatre vues de coûts et partage révocable sont livrés. La partie de recette a été jouée, examinée et annotée : douze contributions, pas douze tours mécaniques imposés. Qualité narrative globale non acquise : défauts précis ci-dessous. Aucun déploiement.

Origine réelle : `/opt/Talevyr-regie`, processus servant PID 526714 (heure attestée dans le contrôle systemd final) le 16 novembre. `qa/prompt11_server.py` valide toutes les empreintes de son manifeste avant import et écrit `instance.json` depuis le processus Uvicorn. `result.json` conserve SHA, origines et empreintes engine/providers/regie. Un worker, profil RPG, base et diagnostic isolés `/var/lib/talevyr-prompt11/`, loopback 18031. Python et dépendances du venv épinglé de release sont réutilisés sans modification.

Les tentatives conservent chacune leur vrai SHA : préparation à ee59d80, interventions initiales à d929390, comparaison/rejeu à 43cfb38, PJ IA après reprise à bb3435c. Ces données historiques n’ont pas été régénérées au SHA final. Les deltas ultérieurs portent surtout sur vues comptables, confidentialité des exports et validation de l’instance; la seule correction de contrat de jeu est l’amorce state_changes. Les tests ciblés et la lecture finale utilisent le contenu final. Code de télémétrie repris explicitement de la branche expérimentale `/opt/Talevyr-openai` (HEAD 7b29935, dernière modification des modules e1b251c75876eb5e53c1a7fa587e387afd9e08de), pas une intégration implicite de cette branche.

Précision de référence : commit exact du module source `e1b251c75876eb5e53c1a7fa587e387afd9e08de`. Seuls `qa/cost_telemetry.py` et `scripts/ai_cost_queue_runner.py` ont été repris.

## Préparation et situation obtenue

Campagne bab22d71-f187-4f4d-bc56-ebeb10547df0, français, deux sièges configurés humains pilotés par Codex (aucun joueur humain indépendant), un PJ IA Sable, PNJ Echo Mar et Custodian Thread. Biographies explicitement confirmées conservées; fiche/règles natives d20_light. La préparation est celle du produit : packs procéduraux/de bibliothèque puis trois enrichissements fournisseur réels. Ce n’est pas une génération intégrale à partir d’une page blanche.

Plan, distribution et ouverture : un appel réussi chacun, résultat validé enregistré, aucun de ces trois checkpoints régénéré aux redémarrages de recette. L’ouverture propose consultation d’une archive expurgée, protection des habitants et consignation des accès; PNJ aux intérêts distincts, possibilités concrètes d’enquête/négociation. L’objectif est jouable, mais le cadre est incohérent : genre fantasy demandé, scenarioMode library implicite, éléments mythos/sci-fi/médiévaux; lieu canonique The Black Lodge Boarding House et ouverture fournisseur Burn Scar. Les biographies éclaireuse/artisan côtoient des fiches Professor par défaut. Attribution principale : sélection/assemblage du contexte; aucun changement silencieux de scénario pour masquer ce défaut.

## Douze interventions et diagnostic

Les liens précis step/attempt et observations sont dans `result.json` et les annotations de la régie; réponses complètes conservées en privé. Chaque ligne distingue utilisabilité de l’invariant mécanique.

| # | Verdict | Observation et attribution |
|---|---|---|
| 1 | utilisable telle quelle | La coursière donne une condition compréhensible de consultation, sans exposer les habitants. Réponse utile et intérêts distincts. |
| 2 | à reprendre | Contribution concomitante refusée 409, non mise en file. Ne pas assimiler réception HTTP et acceptation; raccordement de file à prévoir. |
| 3 | utilisable telle quelle | La consultation expurgée est acceptée sous condition. Aucun transfert d’objet fictif confirmé. |
| 4 | utilisable telle quelle | Accès accompagné proposé, avec consignation de chaque consultation. Autorité fictionnelle distincte des capacités applicatives. |
| 5 | à reprendre | Jet réel 10+3=13 contre 12, progression +1. La proposition clue reste pending: invalid_clue_shape. Mécanique utilisable; proposition structurée non canonique à raccorder. |
| 6 | utilisable telle quelle | Méthode libre de rapprochement des dates acceptée verbalement. Un propos accepté ne vaut pas mutation mécanique. |
| 7 | à reprendre | Je vais est interprété comme une parole adressée au PNJ; aucune position modifiée. Priorité de classification ou clarification d’intention à améliorer. |
| 8 | bloquante avant correction | Le modèle narre le déplacement sans evidence dans state_changes. Le validateur retient toute mutation. Pseudo-exemple de contrat mal formé confirmé; omission fournisseur observée. |
| 9 | utilisable telle quelle | Rejeu après correction: déplacement de Jonah et du guide, autres personnages conservés. Comparaison figée validée sur copie, puis trajet réel confirmé. |
| 10 | utilisable telle quelle | Question personnelle traitée sans jet ni inférence; réponse privée à son auteur. Le contenu choisi est biographique et déjà public, pas une preuve de secret inédit. |
| 11 | utilisable dans ce périmètre | Partage explicite local: acteurs autorisés Jonah et Custodian Thread. Événement absent de l’autre siège. Valide l’audience locale; ne démontre pas une messagerie privée à distance. |
| 12 | utilisable telle quelle | Après redémarrage, Sable propose une vérification à 02 h 14 sans déplacer Jonah ni décider pour lui. Continuité de la campagne active vérifiée; le slot a été consulté séparément. |

Le jet demandé a été déclenché séparément par la commande humaine native : d20 brut 10, Enquête +3, total 13 contre 12; progression +1. Aucun résultat final fixé pour fabriquer un succès. La marque 02h14 est disponible dans l’échange/historique et réutilisée ensuite; sa proposition `clue` reste pending pour `invalid_clue_shape`. Elle ne doit pas être présentée comme un indice validé dans le registre canonique.

Le mouvement #8 a produit une narration d’arrivée sans `evidence`; le moteur a retenu la mutation, conservé la position et signalé technical_failure/unconfirmed_mutation/actionNotConsumed. Défaut d’amorce confirmé : pseudo-JSON mal formé, exigence de preuve au mauvais endroit. Correction générale dans `state_changes.instruction`, sans nom de scénario/PNJ/fixture et sans toucher le validateur. Une seule comparaison appariée : même requête finale figée sauf contrat de mutation corrigé, un envoi supplémentaire, proposition validée sur copie et jamais appliquée à la campagne source. #9 utilise ensuite le vrai moteur et confirme le déplacement de Jonah et du guide aux Archives de Burn Scar. Autres acteurs inchangés.

Concurrence : deux requêtes de sièges distincts reçues pendant la même résolution; l’une est refusée 409 par le verrou courant. Pas de file de contributions acceptées, pas de priorité fictionnelle démontrée. Audience : question personnelle privée puis partage natif avec acteurs `[player_human_1,npc_2]`, événement absent de la projection du deuxième siège. Le contenu choisi est déjà biographique/public : témoin d’audience de l’événement, pas preuve d’un nouveau secret. Partage local prouvé; messagerie distante cloisonnée non livrée. Une parole adressée ordinaire ne devient pas privée implicitement.

Sauvegarde et véritable arrêt/redémarrage de l’instance avant #12 : acteurs, histoire, choix et politiques conservés (hors timestamp updatedAt technique). La campagne active est relue depuis la même base. Le handler load-slot renvoie une copie de sauvegarde distincte, consultée séparément; aucune affirmation de remplacement de la campagne active. Sable réutilise la lacune 02h14 et propose deux pistes sans imposer le choix humain ni déplacer les personnages. La scène avance de +1, deux personnages changent de position; le compteur technique n’est pas le nombre de contributions.

## Politiques et garde

Rythme déclaré : préparation 1800 s acceptées / 180 s timeout par tentative; jeu à la demande 900 s / 90 s. Méthodes versionnées staged_provider_v1 et on_demand_v1, contrats moteur existants, Luna Chat Completions, Flex demandé et réellement servi sur les 14 succès, reasoning_effort=none. Plafonds par fonction persistés; les budgets moteur peuvent les réduire. Pas de secours automatique ni de Batch. L’attente produit, le timeout, la cadence, la fiction et les révisions sont distincts. Une modification collective passe par l’autorité opérateur; les méthodes non implémentées sont refusées.

15 tentatives réelles transportées, 14 avec usage, premier refus 401 sur ancienne clé avec usage absent. Pas de retry identique; autre clé existante du VPS utilisée par stockage protégé, aucun secret imprimé. Sous-total conservateur estimé **0.007748375 USD**, réservation inconnue **0.001670000 USD**, garde totale **0.009418375 USD** sur plafond **1 USD / 80 tentatives**. Ce sont estimations et bornes, pas une facture. Aucune dépense supplémentaire pour remplir les graphiques. Les anciennes estimations conservatrices au tarif Standard haut ne sont pas remises à zéro après ajout du tarif Flex; l’usage brut permet de les auditer. Aucun double comptage du raisonnement, déjà inclus dans la sortie totale.

Tarifs datés du 16 novembre, [documentation officielle](https://developers.openai.com/api/docs/pricing), modèles/Flex/cache/raisonnement/dépréciations référencés dans CONTRACT.md. Entrée ordinaire, cache lu, cache écrit, sortie totale conservés quand rapportés; durée du cache souvent non rapportée, borne 12h explicite. Ne pas prétendre connaître les identifiants HTTP x-request-id non capturés. Les premiers alias historiques restent « non capturée » plutôt que reconstruits depuis une clé. Le registre reste intact, inférences maintenant suspendues.

Chiasme schema 2, project_id=talevyr : [run et tentatives](https://api.chiasme.art/dashboard/couts-ia/runs/prompt11-20261116), ACK durable local, 15 événements; renvoi « already_acknowledged », compteur inchangé. Livraison acquittée ne signifie pas coût complet : une tentative sans usage demeure. Les compteurs exacts locaux restent disponibles si le schéma Chiasme ne représente pas la durée du cache. Pas de second registre budgétaire, pas de modification du service Chiasme.

## Tableau de preuves ciblées

| Cas | Attendu | Observé |
|---|---|---|
| Capture et export | Vraies requêtes, avant/après historiques, pas de secret d’accès | 65 étapes dans HTML autonome; navigation anciennes/récentes Chromium, JSON et CSV 15 lignes; scanner valeurs réelles d’accès négatif |
| Régie | Propriétaire uniquement; annotations hors fiction | Visiteur/joueur 403; HTML échappé; snapshot inchangé par lecture/annotation |
| Coûts | 4 vues avec mêmes filtres/tableaux/devise | Chromium réel, 4 vues + 7 contrôles, sommes identiques, clic graphique et filtres inter-onglets |
| Partage | Opt-in gestionnaire, révocable, aucun accès croisé | Tests détails/pages/exports et navigateur joueur; révocation vide le DOM; régie reste 403; final désactivé |
| Comptabilité simulée | Coût connu, inconnu, réservation ajustée, nouvel essai, doublon | 5 tests sur registre distinct explicitement simulé; aucune seconde charge au règlement/collecte |
| Préparation/copie | Rattacher une fois, pas charger checkpoint ou clone | Test d’attachement dédié et vraie sauvegarde native; clone sans dépense, provenance conservée |
| Lecture pure | Ni génération ni mutation de jeu | Empreinte canon et nombre de tentatives inchangés lors des exports; seulement métadonnées d’auth normales |
| Attente longue | 5h et 53h paramétrées, timeout 17s distinct | Horloge contrôlée : annulation, contexte pertinent, échéance empêchent application; changements sans rapport tolérés |
| Reprise D | Checkpoints conservés dans processus distincts | Recette trois processus réussie : plan1, distribution2 dont échec, ouverture2 dont interruption non enregistrée; issue fournisseur incertaine conservée |
| Invariants A/B | Acquisition par effet canonique, autorité réelle | 6 contrôles ciblés réussis, 68 hors périmètre désélectionnés |

19 tests Prompt11 passent (14 capture/politiques/garde, 5 coûts/accès), 6 A/B, recette D trois processus. Module Chiasme repris : 6 tests source passent, un test d’adaptateur expérimental non repris est désélectionné (attend un symbole privé absent); notre transport a son propre test de capture. Le premier échec de cette suite reste dans les preuves privées, aucune assertion métier abaissée.

Tests de navigateur : création observée à l’écran initial, création effective soumise par API; ouverture, attente, jet, plusieurs états d’interventions et reprise observés sur table réelle; régie et quatre vues de coûts, partage/révocation, HTML autonome et CSV effectivement exercés dans Chromium bureau automatisé. Les contributions ont été pilotées par API, pas toutes saisies au clavier du navigateur. Aucune évaluation mobile ni retour de joueur humain indépendant. Les captures restent privées sur le VPS.

Deux défauts de livraison détectés puis corrigés avant export : anciens reçus contenant lignes/URL d’invitation expurgés avec régression; tri SQLite temporaire bloqué par confinement corrigé avec temp_store MEMORY et indexes de diagnostic. Les requêtes OpenAI ne contenaient pas ces codes. Les premiers échecs restent en historique privé. Le stockage de traces est hors mémoire des personnages; les lectures n’appellent pas le moteur. Le diagnostic ne répare pas rétroactivement des données historiques manquantes.

## Limites et trois priorités

1. Aligner choix de genre, packs/règles/fiches et ouverture retenue. Test suivant : entrée explicite unique, vérifier lieu et fiches avant tout enrichissement puis après ouverture. Cause d’assemblage confirmée, pertinence d’un raisonnement fournisseur non présumée.
2. Raccorder la proposition d’indice au schéma canonique et clarifier les intentions ambiguës. Test suivant : même réponse capturée avec contrat d’indice valide, puis vérifier sa consommation mécanique ultérieure; ne pas promouvoir un récit au canon sans validation.
3. Accuser réception et mettre en file des contributions concomitantes, puis expliciter les canaux privés distants. Test suivant : deux sièges acceptés avant résolution, dépendances/priorité déclarées et témoin d’audience séparé. Ce lot n’a pas livré un ordonnanceur universel.

Production inchangée : a01c4d9, PID235259 depuis12:13:17UTC, NRestarts0, inférences sortantes toujours bloquées, zéro appel payant production de cette passe. Les appels autorisés ci-dessus appartiennent exclusivement à la recette isolée. Anciens worktrees, données et sauvegardes conservés. Accès public, disponibilité continue longue et qualité réelle de tous les modèles/genres hors qualification. Instructions privées et commandes reproductibles : docs/PROMPT11_REGIE_COSTS.md. Aucun nouveau budget ni nouvelle campagne nécessaire pour examiner cette livraison.
