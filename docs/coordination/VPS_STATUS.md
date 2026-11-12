# Reprise et recette VPS Talevyr — 11 novembre 2026

## Cible, données et lancement

- Hôte confirmé : `srv2084640.hstgr.cloud` (`srv2084640`). Le dépôt de travail de production est `/opt/Talevyr-release`; le checkout observé initialement, `/opt/Talevyr`, est resté intact malgré ses nombreuses modifications locales.
- L’ancien lancement était un Uvicorn manuel depuis `/opt/Talevyr` (PID initial 170900), lié à une session shell. Il a été remplacé par l’unité dédiée `talevyr.service`, activée au démarrage, avec un worker Uvicorn sous root, cwd `/opt/Talevyr-release`, interpréteur `/opt/Talevyr/.venv/bin/python`, écoute `127.0.0.1:8000`. Aucune autre application ni le VPS entier n’a été redémarré.
- Après fermeture du shell d’installation, l’unité est restée active. Des redémarrages contrôlés du seul service ont repris les données; le contrôle courant donne `active`, PID 895026, démarré le 11 novembre à 14:05:29 UTC. `/healthz` et `/play` répondent tous deux HTTP 200. Aucun redémarrage complet du VPS n’a été tenté.
- La base active est `/opt/Talevyr/db/langgraph_builder.db`; les références fournisseur sont conservées dans `/root/.config/talevyr/credentials.json` (permissions privées), sans valeur secrète publiée.

## SHAs, sauvegarde et retour arrière

- SHA du checkout initial observé : `1c39a10c6d9b4a3b0132a5bc5119f2af039578f3`.
- Base de reprise de la mission actualisée : `29d66732ce…` (commit annoncé dans la mission; la branche distante a ensuite avancé pendant le travail).
- SHA applicatif final testé, intégré à `main` et effectivement déployé : `40b04f3c7c7a583f05880d6ce61e1a379872a72d`. `origin/main` a été relu et correspond à ce SHA avant le présent commit de rapport. Ce rapport est une intégration documentaire ultérieure; le code déployé reste `40b04f3`.
- Sauvegarde cohérente conservée hors de `/tmp` : `/var/backups/talevyr/talevyr-2026-11-11-pre-systemd.tar.gz`, mode 0600, 5 299 145 octets, SHA-256 `aeeb39dc7a1d8a2ec140f53bd1a17f3762ffcd36ec3b629b8f4579e2b3421527`. Elle inclut une sauvegarde SQLite cohérente et les éléments de reprise requis. La restauration a été testée dans `/var/tmp/talevyr-restore-check-20261111`, sans toucher aux données de production : `PRAGMA integrity_check` = `ok`, 8 tables, une entrée de connexion protégée, 19 artefacts et 34 fichiers de contenu. Le checkout `/opt/Talevyr` et la base active offrent aussi un retour au déploiement précédent; aucune restauration de production n’a été nécessaire.

## Corrections, tests et inspection visuelle

Les corrections ciblées ajoutées à la branche de mission portent sur le déplacement guidé et le rollback des mutations physiques refusées, la sélection et la formulation de preuves privées, la compétence affichée avec les jets, l’exigence d’un libellé d’objet exact dans les mutations IA, l’accès autorisé aux sauvegardes, et la mise en page mobile. Elles étendent les correctifs déjà présents dans la branche reprise. Le comportement reste piloté par l’IA pour le MJ et les PNJ; aucun chantier de moteur déterministe pur n’a été entrepris.

- `qa/run_lot13_checks.py` sur `40b04f3` : 41 suites, 413 tests Python et 79 tests JavaScript réussis, aucun échec. Les dépendances de test sont isolées sous `/tmp/talevyr-test-venv` et `/tmp/talevyr-test-node`.
- La régression ciblée `tests/test_talevyr_vps_regressions.py` passe (24 tests). Les tests couvrent notamment rollback sans conséquence fictive, déplacement guidé, preuves privées étroites, compétence de jet et autorisation des sauvegardes.
- Playwright/Chromium isolé a inspecté `/play`, `/table`, `/character-studio` et `/memory-studio` à 1440 px et 390 px. Les captures bureau/mobile sont conservées dans `qa/artifacts/vps/`. Les pages testées ont répondu 200, sans débordement horizontal du document ni erreur console observée; les écrans vérifiés restent lisibles et utilisables à ces dimensions. Le son, les technologies d’assistance et les largeurs différentes n’ont pas été certifiés.
- Le test élargi d’une suite historique hors Lot 13 a déjà montré un échec distinct (`test_gm_presenter_recovers_on_alternate_slot_after_primary_failure`); il n’est pas présenté comme vert ni attribué à cette livraison sans preuve de causalité.

## Parties réelles et résultats

Deux copies de recette de genres différents ont été jouées par la console et les API publiques, chacune avec 20 interventions humaines. Les campagnes sources et leur historique sont préservés. La supervision IA a été sollicitée par les commandes de jeu normales; aucune écriture directe dans SQLite n’a fabriqué les résultats.

### Fantastique — Les lanternes de Ferbois

- Ouverture au village frontière, avec Maelin Vale, Aster Quill, Sable et Marshal Thorn. Une discussion en plusieurs échanges a établi les inquiétudes distinctes des villages et ce qu’Aster savait réellement du sentier. Cette durée de conversation est un mode de jeu valide, pas un défaut en soi.
- Après des formulations de déplacement trop ambiguës qui n’ont pas déplacé le groupe, une instruction explicite a conduit Maelin et Aster au bosquet; Sable et Marshal sont restés au village. Le retour explicite a replacé les quatre personnages au village. La scène demeure active, progression 1, menace 0.
- Un jet humain demandé a été lancé séparément par le joueur : résultat 13 contre difficulté 12, réussite donnant des traces fraîches comme indice, sans blessure.
- La question privée sur ce qu’Aster avait vu du sentier a d’abord produit des éléments hors sujet. Après correction et redéploiement, la reformulation « qu’a-t-elle vu récemment et que déduit-elle des empreintes ? » a rendu une réponse courte et pertinente : elle n’a vu personne récemment et fonde sa déduction sur les empreintes fraîches. Aucun secret du MJ ni savoir d’un autre siège n’a été inclus. La réponse a ensuite été partagée explicitement; l’état de savoir public a confirmé une entrée partagée.
- La copie a été sauvegardée sous `recette-fantasy-final-20261111`. Son historique contient 20 interventions humaines; le lieu est resté le village frontière.

### Science-fiction — Les échos du relais Nacre

- Ilex Ash, le compagnon Cinder-Loop, Aster et Marshal ont commencé avec des rôles, compétences et lieux de science-fiction. Une première entrée sur un terminal a été racontée sans changement de lieu persistant; le défaut de concordance narration/état a été reproduit. Une instruction de déplacement explicite a ensuite déplacé Ilex et Aster au sas de maintenance, en laissant Cinder-Loop et Marshal au centre. L’état a conservé cette séparation.
- La question privée sans information autorisée sur un code d’accès a répondu qu’aucun élément ne permettait de le connaître. Les questions privées sur les observations attribuées à Aster sont restées limitées aux éléments pertinents.
- Une recherche difficile a demandé un jet visible, avec formule `2d6+3`, difficulté et conséquences annoncées. Le joueur a retiré une première tentative avec `/fin`, sans jet ni impact. Une nouvelle demande a affiché la compétence `investigation`; le joueur a lancé séparément et obtenu 9. L’IA a donné une réussite partielle praticable : progression +1, pression +1; l’état canonique est passé à progression 4, menace 2, sans jet automatique à la place du joueur.
- Deux prises de parole successives auprès d’Aster ont produit des réponses distinctes et utiles, sans imposer un changement mécanique. Elles confirment qu’une séquence conversationnelle peut durer plusieurs interventions sans que cela constitue à lui seul une panne.
- Le transfert de l’objet exact « terminal et matériel de terrain » à Aster a échoué deux fois. L’IA n’a pas confirmé la mutation; l’inventaire est resté inchangé et la réponse a signalé l’échec. C’est un défaut fonctionnel restant à corriger au niveau de l’interprétation/confirmation IA, sans assouplir l’autorité de l’état.
- La sauvegarde publique `recette-sf-final-20261111` conserve une scène active, Ilex et Aster au sas, progression 4, menace 2 et 20 interventions humaines. La sauvegarde antérieure a également été rechargée par le parcours public.

## Coût IA et limites narratives

- Les compteurs des deux copies rapportent ensemble 6 appels de préparation et 11 792 tokens de sortie demandés; en jeu, 39 appels et 26 280 tokens de sortie demandés (20 appels fantastique, 19 science-fiction). Ce sont des plafonds demandés enregistrés par le moteur, pas une mesure des tokens réellement consommés ni un montant facturé.
- `actualBillingKnown=false` et `promptTokensMeasured=false` dans les compteurs. Le solde restant sur l’enveloppe autorisée initiale de 10 € ne peut donc pas être établi ici. Aucun achat, recharge ou relèvement de plafond n’a été fait. Les appels ont utilisé le fournisseur configuré; aucun appel Ollama n’a été utilisé pour la recette réelle. Les essais de réponse Ollama antérieurs n’ont pas justifié de lui confier le rôle de MJ.
- Le défaut majeur reproduit de décalage action/état n’a pas été masqué; les mouvements clairs et privés ont été rejoués après correction. Restent notamment l’échec de transfert d’objet ci-dessus, certains déplacements à formulation ambiguë, des textes de résultat internes parfois en anglais (« No forced mechanical change… » / « The attempt changes… »), et une répétition de noms de PNJ entre genres. Dans la copie SF, une initiative d’Aster a aussi clos un objectif avant que le joueur ait choisi sa stratégie; ce comportement mérite une revue de l’autorité narrative, sans que toute initiative IA ou discussion prolongée soit considérée indésirable.
- Ces deux parties montrent des parcours et défauts concrets; elles ne garantissent pas l’absence de bugs ni l’originalité générale. Les scénarios initiaux ont également proposé une ouverture fantastique avec une mention de personnage absent, à surveiller lors d’une prochaine revue de génération.

## État final et suite concrète

Talevyr est actif et supervisé par `talevyr.service` depuis `/opt/Talevyr-release`; le code réellement servi est `40b04f3c7c7a583f05880d6ce61e1a379872a72d`. Santé et interface publique répondent 200, les données ont survécu aux redémarrages du seul service, la sauvegarde est restaurable et les deux copies de recette ont été conservées.

Prochaine correction applicative recommandée : reproduire puis corriger l’échec de transfert d’objet par le parcours IA et vérifier à nouveau narration, inventaire canonique et sauvegarde/reprise. Continuer ensuite avec les campagnes et contrôles de connaissances privées détaillés dans `docs/CODEX_VPS_MISSION.md`. La validation visuelle aux dimensions inspectées, les deux parties réelles et leurs limites sont documentées; aucune certification de facturation, audio ou accessibilité n’est revendiquée.

## Suite aux défauts de transfert et de déplacement — 11 novembre 2026, 18:00 UTC

Cette section actualise les défauts et l’état de déploiement ci-dessus. Les parties et captures précédentes restent des preuves historiques pour leur propre version.

### Version, intégration et exploitation

- SHA de départ de cette reprise : `54e14c6a46efccfa133836261643924cf0d72ad6`.
- Correctif applicatif testé, intégré à `main` et déployé : `f6c2d22dc24ff4272e220d55a34930876c8cdda7`. La branche de travail unique était `codex/gameplay-fixes-2026-11-11`; intégration fast-forward, sans écraser de modification concurrente.
- Checkout servi : `/opt/Talevyr-release`, branche `codex/vps-status-2026-11-11`, HEAD `f6c2d22`; le checkout local historique `/opt/Talevyr` et ses modifications sont préservés.
- `talevyr.service` a été redémarré seul après déploiement et de nouveau après sauvegarde du parcours. Il est actif, supervisé par systemd, Uvicorn utilise le code du checkout `/opt/Talevyr-release`; `/healthz` et `/play` répondent HTTP 200. Aucun autre service ni le VPS n’a été redémarré.
- La sauvegarde d’exploitation et le test de restauration isolée déjà documentés plus haut restent disponibles. Pour ce parcours, la commande publique de sauvegarde a créé le slot `post-deploy-transfer-movement-20261111` dans la copie de recette de production. Après le redémarrage de Talevyr, le chargement public du slot a restitué lieu, inventaires et présences ci-dessous. Les campagnes historiques n’ont pas été modifiées.

### Causes établies et corrections

**Transfert.** La demande exacte était : « Je confie à Aster Quill mon terminal et matériel de terrain pour qu’elle compare localement les journaux sans modifier les données. Je le lui prête pour l’examen, elle devra me le rendre ensuite. » Le joueur et Aster possédaient chacun un objet au même libellé. Avant correction, le fournisseur citait la déclaration du joueur comme preuve de sa propre narration ou omettait une ligne du transfert/retour ; le validateur refusait alors la proposition et l’inventaire restait intact. Un autre défaut de routage envoyait le retour demandé à la réponse conversationnelle directe d’Aster, hors du parcours MJ qui applique les mutations.

Le correctif a resserré la preuve exigée (extrait exact de la narration publique du MJ, avec le destinataire et l’acceptation dans le bon sens), distingué don/prêt/retour et routé les demandes de transfert seulement quand l’état confirme objet, détenteur et destinataire. Il conserve l’autorité et l’atomicité du serveur, identifie l’objet prêté par son identité canonique malgré le libellé homonyme, et refuse sans mutation une répétition quand le donneur ne possède plus l’objet. Il ne demande pas de confirmation superflue pour un transfert clair.

**Déplacement.** Le fournisseur racontait parfois un déplacement mais produisait une preuve provenant du texte du joueur et une destination abrégée ; le validateur strict ne reconnaissait pas l’abréviation pourtant rattachée au lieu explicitement nommé. Le correctif demande une narration de résultat exploitable et accepte l’abréviation seulement si ses tokens ordonnés correspondent suffisamment au nom d’une destination connue explicitement demandée. La détection distingue déplacements déclaratifs des questions, négations et projets futurs. Elle ne force pas les conversations à faire bouger la scène ni ne déplace automatiquement les acteurs présents.

**Messages français.** Les replis des résultats physiques étaient codés en anglais, indépendamment de la langue du fournisseur. Ils sont maintenant localisés en français. Le récapitulatif s’appuie sur le diff d’état faisant autorité pour ne pas dire « aucun changement » après une mutation effectivement acceptée. Les erreurs techniques restent diagnostiques côté système et ne deviennent pas des conséquences fictives.

### Recette automatisée et IA réelle

- `qa/run_lot13_checks.py` sur le candidat `f6c2d22` : 41 suites, 451 tests Python et 79 tests JavaScript réussis, aucun échec. `git diff --check` réussi. Les tests ciblés transfert/mouvement/français sont inclus dans ce total. Le contrôle statique de déploiement passe ; le contrôle Docker ne s’applique pas à cette installation systemd.
- Sur une copie de campagne SF isolée, avec l’API publique et `openai/gpt-4.1-mini`, le prêt a été accepté. État : inventaire d’Ilex vide, Aster détient deux entrées homonymes, dont l’instance prêtée reste la propriété d’Ilex. La demande de répétition n’a pas dupliqué le transfert. L’ordre « Aster Quill, rends-moi maintenant mon terminal et matériel de terrain » a rendu l’instance prêtée à Ilex ; l’objet original d’Aster est resté à Aster. Le slot de sauvegarde/reprise isolée a conservé ces deux identités et inventaires.
- Après déploiement, le même prêt clair a été rejoué par la console/API publique sur la copie de recette persistante. Le texte du MJ a confirmé l’acceptation ; l’événement canonique de résultat a confirmé le transfert. L’état serveur a retiré l’objet d’Ilex et ajouté une deuxième entrée à l’inventaire d’Aster. Aucun doublon additionnel ni aller-retour automatique n’a été produit.
- Après déploiement, l’action « Je rejoins Cinder-Loop au centre de coordination Mesh, secteur Delta-7 du Voidfront Mesh » a réellement déplacé Ilex et Cinder-Loop au lieu désigné. Aster est restée au sas de maintenance ; Marshal Thorn est resté au centre. Le texte du MJ et l’événement de résultat concordent avec ces positions. Un chargement de sauvegarde après redémarrage a confirmé les mêmes positions et inventaires.
- Les journaux systemd confirment les requêtes `/action`, `/save`, `/load-slot`, puis le démarrage réussi de l’unique service Talevyr. Le code chargé a été vérifié par le cwd du processus et le HEAD du checkout servi.
- Usages affichés pour la copie de recette du parcours déployé après les deux actions : 21 appels live / 14 040 tokens de sortie demandés ; préparation : 3 appels / 5 896 tokens demandés. Ce sont les compteurs cumulés visibles après l’essai, pas une mesure marginale fiable. `actualBillingKnown=false`, tokens de prompt non mesurés ; coût monétaire et solde disponible sur l’enveloppe initiale de 10 € restent inconnus. Aucun achat ni recharge.
- Trace expurgée des cas candidats : `qa/artifacts/vps/2026-11-11-gameplay-regressions.json`. Aucun secret ni jeton n’y figure.

### Limites et suites

- Une mutation de transfert acceptée a été rejouée avec un fournisseur réel et persistée après redémarrage. Le refus d’un transfert illégitime est couvert par les régressions automatisées, mais aucun refus réel avec fournisseur n’a été rejoué après cette correction.
- La correction du déplacement est testée unitairement pour question, négation, futur et ambiguïtés ; les vérifications IA réelle/déployée de cette passe couvrent un déplacement explicite. Une clarification réelle puis son annulation n’ont pas été rejouées.
- Les connaissances privées et l’isolation entre sièges n’ont pas été rejouées dans cette passe ; les résultats antérieurs restent historiques, pas une validation de `f6c2d22` sur ces dimensions. Les campagnes multi-genres de 20 interventions ne sont pas rejouées ici.
- Aucun fichier d’interface n’a été modifié. Les captures bureau/mobile précédentes restent valides pour l’ancienne version inspectée ; aucun nouveau contrôle visuel du navigateur n’a été effectué pour cette livraison backend. Une revue visuelle est à refaire si les modifications d’interface deviennent nécessaires.
- Les longues conversations restent un mode de jeu valide : aucune pression, progression automatique, scène ou dépense tactique n’a été ajoutée pour les raccourcir.
- Prochaine action concrète : rejouer avec un fournisseur réel les refus/ambiguïtés et la question privée avec deux sièges, puis inspecter les écrans visuellement si des corrections frontend sont nécessaires. Le code transféré et déplacé est toutefois livré, actif et vérifié après sauvegarde/reprise.

## Lot gameplay vivant — 11 novembre 2026

### Version et contrôles

- Dépôt récupéré avec `git fetch origin`; base documentaire/app de cette passe : `e5e2482a846851129c41ae8ffa8ea110f03e1a5d`. Branche de travail dédiée : `codex/world-driven-gameplay-2026-11-11`.
- SHA applicatif testé : `99a308beea97933fa6703e4fb5408b24085182b5` (`Add world-grounded living campaign gameplay`). Le commit comprend les régressions ciblées et une trace expurgée. `git diff --check` passe.
- `qa/run_lot13_checks.py` sur le candidat : 42 suites, 456 tests Python et 79 tests JavaScript, tous avec code retour nul. Le total antérieur de référence (41 suites, 451 Python, 79 JavaScript) est augmenté des cinq tests v298.
- Suites ciblées après les modifications finales : 41 tests Python (v298, v295, v296, v283) réussis ; le test table UI a aussi passé ses 7 contrôles DOM. Le test source v296 vérifie les libellés de résumé du dernier passage inter-scène et des éléments persistants.
- Le serveur candidat utilisait une copie SQLite cohérente, distincte de la base de `talevyr.service`, sur le port loopback 8002. Il a été arrêté après les essais. Après intégration et déploiement, le code applicatif servi correspond au commit testé `99a308beea97933fa6703e4fb5408b24085182b5`; le commit intégré et déployé est `5220cd96e83b947e413741893854d3264c7b205f` (la différence est le compte rendu et l’artefact de recette).

### Changements livrés dans le candidat

- La campagne fournit cinq formes de situation avec conflit, enjeux, pression, démarches possibles et formes de résolution. Le profil de style intervient dans le choix : sur le même squelette d’enquête, `mystery_pressure` et `intrigue_web` proposent des dynamiques différentes. Les scènes récentes sont comparées par objectif et pression ; le MJ IA reçoit la consigne de changer de structure quand elle se répète sous d’autres noms, sauf conséquence établie qui justifie un retour.
- À l’ouverture, le style choisi est rendu visible dans le cadre de scène en français et plusieurs pistes déjà préparées sont présentées comme des possibilités, sans en faire un menu obligatoire. La sélection déterministe par graine choisit parmi les fronts, entrées et amorces préparés ; les enjeux et issues restent arbitrés par le MJ IA. Aucun moteur de narration déterministe pur n’a été ajouté.
- Le prompt vivant du MJ reçoit le lieu, l’objectif et la pression courants, les structures de scènes précédentes, les formes adaptées au style, les compétences et le matériel réels du PJ agissant, son développement canonique, les faits historiques accessibles à ce PJ, ainsi que les objectifs pertinents des PNJ/compagnons et des fronts. Les objectifs privés sont identifiés comme contexte MJ, non comme savoir du PJ. Le choix courant du joueur reste explicite dans ce prompt. Une conversation utile n’est pas interrompue et n’a pas à déclencher une progression tactique.
- Les historiques et faits privés sont filtrés selon le siège agissant jusque dans le prompt complet et les réponses conversationnelles. La nouvelle carte de table montre le dernier passage inter-scène et les éléments persistants publics.

### Jeu réel avec le fournisseur

- Sur une copie isolée, une question demandant le chemin vers le sas et précisant « je ne pars pas » a reçu une réponse conversationnelle d’Aster ; aucune position n’a changé.
- Sur le SHA `99a308beea97933fa6703e4fb5408b24085182b5`, l’ordre « Je rejoins Aster Quill au sas de maintenance, seul. Cinder-Loop reste au centre de coordination Mesh. » a produit une narration du MJ OpenAI et une mutation cohérente : Ilex rejoint Aster ; Cinder-Loop et Marshal restent au centre ; Aster ne bouge pas. Le lieu de scène devient le sas.
- Une copie distincte a reçu une demande de don à Aster alors qu’elle était dans un autre lieu. La génération a basculé sur le repli technique français ; aucun inventaire ni événement canonique n’a changé. C’est un résultat sans mutation, mais pas une preuve d’un refus du MJ motivé par la fiction.
- Une tentative séparée de prendre de force l’objet tenu par Aster a déclenché un jet manuel `2d6+3`. Après le résultat classé « réussite nette », le fournisseur n’a pas produit de résultat MJ exploitable : le repli de continuité a laissé les inventaires et la chronologie intacts, mais la résolution mécanique a fait passer la scène à `resolved` (progression 5, menace 2) sans résoudre l’acquisition tentée. Ce défaut de concordance action/résultat reste ouvert et n’est pas présenté comme corrigé par ce lot.
- Une sauvegarde publique de la copie candidate, un redémarrage de son processus isolé, puis un chargement public du slot ont conservé positions, état de scène et progression. Après le redémarrage de production, une lecture publique du slot `post-deploy-transfer-movement-20261111` sur la copie SF a restitué Ilex et Cinder-Loop au centre, Aster au sas, et Marshal au centre. Aucun historique de campagne originale n’a été modifié.
- Les compteurs visibles sur les copies de recette indiquaient 28 appels live et 18 360 tokens de sortie demandés pour la copie jouée sur `99a308beea97933fa6703e4fb5408b24085182b5`. Une copie d’essai distincte ayant inclus une tentative supplémentaire affichait 30 appels et 19 800 tokens demandés. Ce sont des compteurs cumulés et des plafonds demandés, pas la consommation marginale. `promptTokensMeasured=false`, `actualBillingKnown=false`; coût et solde restant de l’enveloppe initiale de 10 € inconnus. Aucun achat, recharge ou relèvement de plafond.
- Trace expurgée : `qa/artifacts/vps/2026-11-11-world-gameplay.json`.

### Variantes, fiche, vécu et décision

- Les tests v298 gardent le monde et le squelette d’enquête identiques et ne changent que le style : l’enquête met en avant témoignages et preuves, l’intrigue sociale met en avant promesses, réputation et conditions d’accord. Douze graines de recette donnent plusieurs lieux d’entrée tout en gardant la même situation préparée disponible.
- Les comparaisons unitaires font varier un facteur à la fois : Investigation/Discrétion et matériel de la fiche modifient le contexte de démarches ; un fait canonique acquis et visible par le PJ apparaît dans son contexte de MJ ; une déclaration différente modifie l’action que le MJ doit résoudre. Les contrôles de développement canonique et de fondamentaux des règles restent verts.
- Cela prouve la transmission des facteurs aux cadres de décision du MJ et les mutations de lieu réelles ; cela ne prouve pas encore, par parties complètes, la variété de plusieurs campagnes, les effets relationnels persistants d’une promesse, une initiative de faction effectivement jouée, ni une proposition de compagnon suivie d’une décision laissée aux joueurs.

### Vérifications restantes

- **Priorité haute :** rejouer un refus de transfert avec une raison fictionnelle fournie par le MJ et vérifier narration, événement et inventaire. Le cas réel ci-dessus a atteint un repli technique.
- **Priorité haute :** corriger ou circonscrire l’acquisition tentée contre un objet détenu par un PNJ : le test réel a exposé une scène résolue sans que l’objet change de détenteur. Ne pas élargir l’autorité de mutation sans contrat explicite.
- **À rejouer :** déclaration de déplacement ambiguë, clarification ciblée, annulation, puis destination choisie ; la question et la négation réelles n’ont pas déplacé le PJ comme attendu, et les tests couvrent séparément des cas de classification.
- **À rejouer :** visibilité privée de A contre un siège B indépendant, partage limité au fait choisi, puis sauvegarde/reprise. Les tests vérifient le filtrage actor-scoped du prompt complet, mais la copie réelle ne comportait qu’un siège humain.
- **Qualité et interface :** aucune capture visuelle fraîche du nouveau résumé de continuité n’a été prise sur cette version ; seuls DOM/tests source et l’ancien contrôle visuel restent disponibles. Deux styles ont été comparés en génération structurée, mais aucune deuxième campagne réelle de style social n’a été jouée.

### État de service

- Intégration fast-forward à `main` : `5220cd96e83b947e413741893854d3264c7b205f`. Déploiement par fast-forward dans `/opt/Talevyr-release`; seul `talevyr.service` a été redémarré. Le processus PID `1386716` est actif sous systemd, son cwd est `/opt/Talevyr-release`, et son code applicatif correspond au SHA testé `99a308beea97933fa6703e4fb5408b24085182b5` (HEAD de déploiement `5220cd9`, avec seulement le rapport/artefact documentaire en plus). `/healthz`, `/play` et `/api/play/catalog` répondent HTTP 200 après redémarrage. Les journaux confirment un arrêt propre de l’ancien PID et le démarrage du nouveau. Le slot de recette a été rechargé par l’API publique après ce redémarrage. La partie de continuité avec transfert/refus, l’acquisition de l’objet et deux sièges demeure une limite explicite.

## Réussite mécanique et acquisition contestée — 12 novembre 2026

### Version et périmètre

- Base distante vérifiée par `git fetch origin` : `3797e730c4a9aedf9caba028dd28e7e56e2078af` (`main`). Travail isolé dans `codex/persistent-action-resolution-2026-11-12`; le checkout historique `/opt/Talevyr` et ses changements locaux n’ont pas été modifiés.
- Référence de service au début du lot : `5220cd96e83b947e413741893854d3264c7b205f`, `/opt/Talevyr-release`, unité `talevyr.service` active. Le test a utilisé une sauvegarde SQLite cohérente de la base de production et un candidat isolé sur le port 8002. Aucune partie historique ni base de production n’a été utilisée pour muter les essais.
- SHA de code testé : `ec8ed272d6802c6840bfeadce0920a444700c530`. Intégré à `main` dans `000a48de8505df003474dbe94b239f18d147ce7c` et mis en service après redémarrage de Talevyr. Le checkout de `/opt/Talevyr-release` a ensuite été fast-forward au commit documentaire `9c909d9129f9dd057e762fe579c5ec444e2dabf5` sans autre redémarrage ; les fichiers applicatifs restent identiques au SHA testé `ec8ed27`.

### Défaut reproduit et correction

La reproduction de référence était : « Je récupère de force le terminal et matériel de terrain qu’Aster Quill tient, sans lui demander. » Le joueur a lancé `2d6+3` et obtenu une réussite nette (13). Le présentateur MJ a échoué, puis le repli technique a répondu. L’objet est resté détenu par Aster alors que la progression de scène est passée de 3 à 5 et que la scène a été marquée résolue.

La cause était dans le raccord entre classification et mutation : les dons/prêts et acquisitions simples étaient reconnus, mais pas la prise contestée affirmative. L’arbitrage ne transmettait donc pas un effet persistant à valider avant l’avancement de la scène. Le repli n’a pas annulé une action déjà lancée aux dés, puis la résolution a pu fermer la scène sans conséquence d’acquisition.

Le correctif reconnaît la prise contestée si la déclaration est affirmative, le PJ est humain, la cible nommée est un PNJ/compagnon présent au même lieu et un seul objet détenu correspond. La mutation `seize` passe par le validateur existant, exige une réussite, conserve le propriétaire canonique et déplace uniquement le détenteur. Le repli français décrit cette conséquence validée sans appel IA supplémentaire. Sur un échec, il indique que l’objet reste au PNJ. Les questions, négations et projets futurs ne sont pas interprétés comme une acquisition.

La régression couvre la réussite nette suivie du repli MJ, le changement unique du détenteur avant clôture, le propriétaire et l’identité conservés, la persistance après sauvegarde/reprise et le rejet d’une seconde mutation. Un test séparé établit qu’un échec ne change pas la possession. Les historiques de partie ne sont pas réécrits.

### Tests

- `tests/test_talevyr_vps_regressions.py` : 67 passés.
- `qa/run_lot13_checks.py` : 42 suites Python, 461 tests Python, 12 suites JavaScript, 79 tests JavaScript, aucun échec. Les cinq tests ajoutés portent le total Python au-dessus de la référence antérieure 456.
- `git diff --check` : réussi.
- Ces résultats sont automatisés sur le candidat isolé. Ils ne sont pas une partie réussie avec fournisseur réel.

### Fournisseurs et partie réelle

- La connexion OpenAI existante a été contrôlée par l’endpoint public de validation sur le candidat. Le fournisseur l’a refusée (HTTP 422, réponse d’authentification 401) ; aucune inférence réussie avec cette clé n’est établie.
- Ollama `qwen3:8b` a dépassé le délai de démarrage d’inférence, sans réponse exploitable. `qwen3:0.6b` a passé la validation du fournisseur en 4,7 secondes. Une campagne d’intrigue sociale en français a ensuite été créée par l’API publique normale sur la base de recette et reliée à ce modèle. La génération réelle du scénario a échoué après plus de quatre minutes et la campagne est passée à `blocked_recoverable`; aucune scène jouable ni intervention de joueur n’a été obtenue. Cette tentative ne valide donc pas le gameplay ou la qualité narrative.
- Les appels Ollama sont locaux et sans facturation API. Aucun appel payant n’a réussi dans ce lot. La facturation et le solde restant sur l’enveloppe initiale de 10 € demeurent inconnus ; aucun achat ni recharge n’a été réalisé.
- Les cas à rejouer dès qu’un fournisseur opérationnel est disponible : acquisition avec jet réussi et repli, refus motivé par le MJ, déplacement avec clarification/annulation, et isolation puis partage contrôlé entre deux sièges avec sauvegarde/reprise.

Trace expurgée : `qa/artifacts/vps/2026-11-12-persistent-action-resolution.json`. Elle distingue le résultat automatisé du parcours fournisseur échoué et ne contient pas de jeton ni de code de partie.

### Déploiement

Après la sauvegarde cohérente `/var/backups/talevyr/pre-gameplay-20261112.db` (221 908 992 octets, SHA-256 `e1fde35e4f9ccc33af0d45271b9f43bc6d41a35237a6cb858ccbec71ba0b8f28`), une restauration dans un fichier isolé a passé `PRAGMA integrity_check`. Le fast-forward du checkout de service au commit intégré `000a48d` a été suivi du redémarrage du seul `talevyr.service`. L’unité est active sous PID 2944223 et utilise `/opt/Talevyr-release`. `/healthz`, `/play` et `/api/play/catalog` répondent HTTP 200 ; les journaux montrent le démarrage Uvicorn sans erreur. Le contenu applicatif servi est identique à `ec8ed27`. Le fast-forward documentaire ultérieur à `9c909d9` n’a pas modifié le code exécuté.

Après le redémarrage, le parcours public a créé une sauvegarde d’une copie de recette préexistante, puis a rechargé le slot par l’API : sauvegarde HTTP 200, chargement HTTP 200, état de scène et acteurs présents dans la copie restaurée. Cette opération n’a pas modifié la campagne historique ; elle a créé une copie de vérification distincte. Les tests de déploiement confirment l’accès public et la reprise de données, mais ne remplacent pas les actions de jeu restées sans fournisseur fonctionnel. L’état final du service est sain ; les cas de gameplay réel ci-dessus restent à rejouer avec un fournisseur qui répond.

## Émetteur des relevés de recette Chiasme — 12 novembre 2026

- Base de travail vérifiée après `git fetch origin` : `main` à `4575aca62a2c947ae356f4b50c4ccf352e05e436`. Modifications réalisées dans le worktree isolé `/opt/Talevyr-openai`, sans modifier `/opt/Talevyr` ni toucher aux services de production. Le candidat a été testé, mais n’a pas été déployé.
- SHA testé : `35697074368502511c0505cffe3230627a7ee557`. À la livraison de ce rapport, ce SHA n’est pas intégré à `main` ni déployé ; le service reste sur son état antérieur.
- L’adaptateur Python Talevyr émet un relevé par appel fournisseur réel. Il reprend les champs du schéma v1, le modèle/mode effectifs, l’identifiant de requête, les usages disponibles et `custom_id` pour Batch. Les prompts système, demandes utilisateur et réponses autorisés sont rangés séparément sous `content`; ils ne sont pas ajoutés à l’historique de jeu. Les tentatives sont écrites par remplacement atomique et synchronisées sur disque avant tout envoi.
- Un seul lot par `run_id` contient le rapport Markdown expurgé et tous les relevés. L’envoi exige HTTPS, utilise le jeton d’écriture en Bearer et `Idempotency-Key: Talevyr:<run_id>`. Le fichier reste en attente jusqu’à l’accusé d’acceptation portant le même `run_id`. Un renvoi réutilise le même corps, les mêmes IDs de tentatives et le même rapport. Les événements d’une nouvelle requête fournisseur ont un nouvel `attempt_id`. Un lot interrompu est finalisé avec `incomplete=true`.
- Répertoire par défaut : `~/.local/state/talevyr/qa-cost-outbox`, avec répertoire privé (0700), fichiers privés (0600), écriture atomique/fsync. Contrôle opt-in du runner : `CHIASME_COSTS_RUNNER=1` et `CHIASME_COSTS_RUN_ID`. Documentation et exemples : `qa/COST_TELEMETRY.md`.
- Tests sans dépense : collecteur indisponible garde le lot, puis un accusé `accepted` vide la file ; acceptation suivie d’un accusé perdu renvoie exactement le même corps et conserve une ligne/rapport ; un lot non finalisé reste en file et un lot finalisé incomplet porte bien son marqueur. Les scénarios utilisent des collecteurs et réponses fournisseurs simulés.
- `qa/run_lot13_checks.py` sur le candidat : 43 suites (31 Python et 12 JS), 471 tests Python, 79 tests JavaScript, aucun échec. Les 28 tests ciblés d’émetteur/adaptateur passent également. `git diff --check` passe.
- Aucun appel IA payant ni appel réel au collecteur n’a été fait pendant le test de l’émetteur. `CHIASME_COSTS_ENDPOINT` et `CHIASME_COSTS_WRITE_TOKEN` ne sont pas présents dans l’environnement observé ; aucun lot réel n’a donc été envoyé ou artificiellement reconstitué. Aucun appel fournisseur n’a été fait par ces tests ; facturation de ce lot : aucune.
- NimAgent n’est pas présent dans les worktrees de cet environnement ; le raccord NimAgent/`TokenUsage` n’a pas été implémenté ni vérifié.
- Prochaine action concrète pour l’envoi réel : définir l’endpoint HTTPS et le jeton d’écriture limités au projet dans l’environnement du runner VPS, activer l’opt-in, terminer une recette avec son rapport expurgé, puis vider la file avec `python -m qa.cost_telemetry --flush-pending`. Le test n’exige aucune modification des secrets OpenAI ni redémarrage de Talevyr.

Trace expurgée : `qa/artifacts/vps/2026-11-12-chiasme-cost-telemetry.json`.

### Adaptation au lot Chiasme v2 et premier envoi — 12 novembre 2026

- Le dépôt de référence est `main` à `4575aca62a2c947ae356f4b50c4ccf352e05e436`; la branche de travail reste `codex/openai-role-qualification-2026-11-12`, sans modification du checkout de production. Le code de l’émetteur est testé localement, mais non déployé; aucun service n’a été redémarré.
- SHA du code candidat testé puis poussé sur la branche dédiée : `5d8a478b73ab9887843c8b1beecb867c1af75808`. Il n’est pas intégré à `main` et n’est pas servi par `talevyr.service`. Le SHA a été confirmé sur la référence distante.
- L’interface initiale v1 ne correspondait pas au contrat actuel. Elle a été adaptée au `run_batch` schema `"2"`, `project_id=talevyr`, `report_markdown`, `attempts[]`, `prompt` et `response` séparés. Le client reconnaît uniquement l’ACK `ok=true`, `kind=run_batch`, et le même `run_id`; une réponse `duplicated=true` est acceptée comme ACK de retry.
- Une file JSONL durable, avec verrou, fsync, mode 0600 et retrait de ligne après ACK valide, est disponible à `/var/lib/talevyr/ai_cost_queue.jsonl`. Le jeton d’écriture est conservé dans `/root/.config/talevyr/chiasme-ai-cost.env` (0600; répertoire 0700), hors du dépôt. Aucun secret ne figure dans la trace ni dans Git.
- Lot rétrospectif `talevyr-openai-role-qualification-20261112-v1` : le service Chiasme a confirmé HTTP 200, `ok=true`, `kind=run_batch`, même `run_id`, `duplicated=false`; URL de rapport retournée par le serveur. Huit tentatives enregistrées : six avec compteurs et deux `usage_unknown`. Le rapport précise qu’il est incomplet pour la recette de gameplay globale. Les prompts/réponses bruts ne figuraient pas dans la trace source et n’ont pas été fabriqués. Pas de consommation IA nouvelle pour l’envoi Chiasme.
- **Incident de file à signaler :** le premier vidage a également transmis trois lignes de tests synthétiques déjà présentes dans la file (`run-001`, `run-retry`, `ready-run`). Elles provenaient des fixtures locales de tests et ne représentent pas des appels fournisseur réels. L’ingest ne documente qu’une route d’écriture, sans suppression; la file locale est maintenant vide. Ces trois lignes sont à retirer/annoter dans l’interface d’administration Chiasme par un administrateur, car le jeton limité à l’écriture ne permet pas de les supprimer. Aucun prompt, secret ou usage réel n’était dans ces lots de test. La cause de leur persistance locale n’est pas encore établie; le runner a depuis été durci pour que les spools de tests utilisent leur file isolée par défaut.
- Vérifications sans dépense : panne simulée conserve la ligne, retour du collecteur vide la file; ACK perdu suivi d’un retry renvoie le même JSON et les mêmes IDs; enqueue répété ne crée pas une seconde ligne; accusé dupliqué accepté. `tests/test_cost_telemetry.py` : 7 réussis. `qa/run_lot13_checks.py` avec `NODE_PATH=/tmp/talevyr-qa-jsdom26/node_modules` : 43 suites, 472 tests Python, 79 JavaScript, tous réussis. La première exécution sans `NODE_PATH` a échoué sur 11 suites JS faute de résolution de jsdom; elle a été relancée avec le chemin isolé correct. `git diff --check` passe.
- Commandes disponibles : `python scripts/ai_cost_queue_runner.py enqueue-batch --project talevyr --file lot.json` puis `python scripts/ai_cost_queue_runner.py flush --project talevyr`. Un lot incomplet conserve `status=incomplete`. Pour éviter de joindre accidentellement des données de test, examiner les lignes présentes avant tout flush partagé.
- Lot 2 Chiasme n’accepte pas de suppression selon le contrat lu. Prochaine action concrète : faire retirer ou annoter les trois runs synthétiques dans l’interface Chiasme, puis les prochaines recettes pourront alimenter uniquement la file propre. L’application reste sur son SHA précédemment servi; ce lot de télémétrie n’est pas installé sur Talevyr.

Trace expurgée : `qa/artifacts/vps/2026-11-12-chiasme-cost-queue.json`.

### Smoke schema 2 Talevyr et NimAgent — 12 novembre 2026

- Les deux configurations d’écriture sont stockées sous `/root/.config/{talevyr,nimagent}/chiasme-ai-cost.env` avec mode 0600; répertoires 0700. Les valeurs de jetons ne sont ni dans le dépôt ni dans ce rapport.
- Deux lots fictifs ont été envoyés, chacun avec un rapport Markdown et deux tentatives : une avec compteurs de fixture (9 entrée, 3 sortie), l’autre avec `usage_unknown=true`. Les prompts et réponses sont signalés comme synthétiques. Aucune inférence n’a été appelée; ces chiffres n’indiquent aucune consommation fournisseur réelle.
- Talevyr : run `talevyr-chiasme-schema2-smoke-20261112-a`. Premier ACK `duplicated=false`; renvoi du même fichier JSON, mêmes `run_id` et `attempt_id`, ACK `duplicated=true`. L’ACK initial retournait les pages privées du rapport et des échanges.
- NimAgent : run `nimagnet-chiasme-schema2-smoke-20261112-a`. Premier ACK `duplicated=false`; renvoi du lot identique, ACK `duplicated=true`. Les pages rapport/échanges ont été retournées dans l’ACK initial.
- Pour les deux projets, les files JSONL sont revenues à zéro ligne après les ACK. Les lignes ont utilisé exactement les `project_id` `talevyr` et `nimagnet`.
- Le dépôt NimAgent et `code_zero_cli` ne sont pas installés dans les chemins de travail de ce VPS. Le lot NimAgent a donc été envoyé par le runner Python Talevyr compatible avec le même contrat schema 2, et non par `code_zero_cli drain-costs`. Le récepteur Chiasme et l’idempotence ont été vérifiés, mais le raccord local de la PR #4 à son CLI reste à valider dans l’environnement qui contient NimAgent.
- La capture des URLs privées, du marqueur `duplicated` et des ancres d’étape a été ajoutée à l’émetteur Talevyr. Lot 13 exécuté sur la version juste avant cet ajout : 43 suites, 472 Python, 79 JavaScript, zéro échec; les 7 tests ciblés ont ensuite repassé après l’ajout. Le commit complet sera référencé dans le commit documentaire suivant. Aucun déploiement Talevyr n’a eu lieu.

Trace : `qa/artifacts/vps/2026-11-12-chiasme-schema2-smoke.json`.
