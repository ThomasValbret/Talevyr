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

## Frontière d’autorité RPG — lot B, 13 novembre 2026

### Base, périmètre et état de livraison

- `origin/main` après `git fetch origin` : `4575aca62a2c947ae356f4b50c4ccf352e05e436`. Travail isolé dans `/opt/Talevyr-lot-b`, branche `codex/lot-b-rpg-authority-2026-11-13`. Les worktrees `/opt/Talevyr`, `/opt/Talevyr-release`, `/opt/Talevyr-lot-a` et les autres branches observées n’ont pas été modifiés. Aucun changement de A n’a été importé : B ne dépend pas de son correctif applicatif.
- SHA candidat : à renseigner au commit de cette section. Modifications testées, non fusionnées et non déployées. Le service actif n’a pas été redémarré ou modifié ; l’origine exacte de son code chargé reste au lot J.
- Profil testé : `TALEVYR_SERVER_PROFILE=rpg`, réglage de lancement serveur non contrôlable par le client. Valeurs permises `rpg` et `workbench`; toute autre valeur interrompt l’import/démarrage au lieu de réactiver l’atelier par défaut. La valeur par défaut est `rpg`.
- Dans le processus pytest, `main`, `branch_demo.engine`, `branch_demo.router` et `branch_demo.memory_cluster` ont été vérifiés sous `/opt/Talevyr-lot-b`. SQLite, credentials de test et artefacts ont été placés sous `qa/runtime/lot-b-20261113`; aucune base ou campagne réelle n’a été utilisée.

### Surfaces inventoriées et décision

| Surface effectivement montée en RPG | Décision et contrôle |
|---|---|
| `/healthz`, pages `/play`, `/table`, `/player`, studios et `/play-assets/*` | Gardées. Pages/catalogues/options ne renvoient pas d’état privé de campagne. Le catch-all React de GraphWrite n’est pas monté en RPG. |
| `/api/play/catalog`, options de génération, compatibilité et documentation | Gardées comme lecture de contenus/configuration partagés. `/bootstrap` crée une nouvelle campagne via le parcours RPG. Les générations de monde/campagne restent protégées par le contrôle admin existant. |
| `/api/play/sessions/{id}/lobby` et `/lobby/join` | Gardées publiques pour le flux de découverte/jonction ; le lobby public est minimal et ne révèle ni code, briefing privé ni contenu de préparation. La jonction exige le code de jonction et émet une capacité de siège. |
| `/authorize-manager` | Gardée comme échange explicite du code hôte contre une capacité opérateur liée à cette session. Code invalide refusé. Cette capacité n’accorde aucun accès à une autre campagne. |
| Toutes les autres routes `/api/play/sessions/{id}…` : vue, sync, SSE de préparation/tour, chat et votes, commandes, mémoire, continuité, régie, événements canoniques, sauvegardes et chargement | Dépendance de route deny-by-default avant exécution. Les commandes joueur conservent leurs scopes; les mutations non explicitement joueur nécessitent `authority:manage_session`; la régie/données canoniques exigent le scope opérateur. Les handlers conservent leurs validations d’acteur, de siège et de rôle. Les résultats mémoire joueur sont filtrés par visibilité et acteur avant projection. |
| `/api/provider/settings/*` | Gardées avec `require_local_settings`; non substituées par CORS ou le proxy. Parcours de paramètres hors matrice exhaustive B. |
| `/api/projects*`, `/api/sessions*`, `/api/ws/{session_id}`, `/api/ws/run/{session_id}`, `/api/artifacts*`, `/compile` | Retirées du profil RPG par non-montage. Les anciens GET génériques renvoient 404 ; le WS historique n’accepte pas la connexion. Ces routeurs et leurs stockages restent disponibles dans le profil distinct `workbench`. |
| `/api/play/character/library`, `/api/play/library/{kind}` et génération/écriture d’assets partagés | Conservées comme bibliothèque d’auteur globale du serveur, hors espace privé d’une campagne. Les générateurs autorisés utilisent le contrôle admin actuel. Ces surfaces d’authoring global n’ont pas été incluses dans la matrice d’autorité multi-campagne et restent à qualifier séparément si une séparation par compte est souhaitée. |

Le lancement Linux `--surface-mode jdr` fixe `TALEVYR_SERVER_PROFILE=rpg`; `--surface-mode editor` fixe `workbench`. Le lanceur Windows applique le même réglage au processus. Compose fixe explicitement `rpg`. Le dry-run des deux modes a confirmé la commande et le profil. Le worktree ne contient pas son propre `.venv` ni `client/node_modules`, donc ces dry-runs ne prouvent pas l’installation des prérequis du lanceur. Un sous-processus a réellement démarré le profil workbench sur une DB temporaire et testé le builder et sa synchronisation WebSocket.

### Preuves multi-campagnes

Le test `tests/test_lot_b_rpg_authority_boundary.py` crée C1 (sièges A/B) et C2 (siège C2) dans la même base SQLite isolée, par les routes normales de bootstrap et de jonction. Des marqueurs synthétiques servent à reconnaître le filtrage. La fixture prépare les faits internes, mais l’autorisation, les lectures, les commandes, la mémoire et les sauvegardes sont exercées via l’API réelle ; aucun contrôle d’accès n’est mocké.

- Visiteur : reçoit 401 sur vue, sync, mémoire et flux de préparation ; son écriture de chat est refusée sans changement d’état ni de révision.
- Sièges : A lit son briefing et son fait privé, B lit le sien ; aucune vue ou recherche mémoire ne révèle le marqueur privé de l’autre ni le marqueur GM. A ne peut ni lire la vue de B, ni émettre une commande au nom de B, ni écrire sur son siège. Le chat propre de A fonctionne.
- Hôte : le code hôte valide émet une capacité opérateur; un code invalide est refusé. L’hôte lit la régie, interroge les mémoires GM/de B dans C1, et reçoit le flux de préparation; un joueur ne peut accéder à la régie. Le flux de tour joueur est disponible mais sa projection ne contient pas les tokens bruts synthétiques.
- Campagnes : les capacités joueur et opérateur de C1 ne lisent pas C2 malgré des identifiants C2 existants. La mémoire de C1 ne renvoie pas le fait C2. Le siège et l’hôte de C2 gardent leurs lectures légitimes.
- Sauvegarde : l’hôte de C1 sauvegarde et liste ses slots, puis recharge le slot par route publique ; le chat synthétique est toujours présent après reprise. Le joueur ne peut ni lister ni créer de slot. L’hôte C1 ne peut pas charger directement l’identifiant de session C2, bien que cette campagne existe.
- Jeu : `/play` répond 200, le parcours de création/jonction et les commandes de lobby fonctionnent dans le candidat. La création et la sauvegarde d’une partie en jeu nécessitant un fournisseur n’ont pas été exercées ; aucun appel fournisseur n’a eu lieu.
- Atelier : dans un sous-processus isolé en profil `workbench`, création d’un projet/session et écriture/récupération du marqueur `workspaceTree` via `/api/ws/{session_id}` fonctionnent avec `Origin: http://localhost`. Un profil invalide échoue au démarrage.

L’ancienne persistance d’un marqueur via `/api/ws/{session_id}` avec Origin localhost est donc reproduite comme comportement valide du profil workbench, et le même chemin est absent en RPG. Les API de collaboration et le WebSocket ne sont pas réexposés par une route SPA 200 trompeuse.

### Tests, premiers échecs et limites

- Première exécution ciblée : 1 succès et 2 échecs de assertions du test (la réponse de recherche reflétait le texte de requête du test et le WS workbench envoyait `users` avant `init`). Les assertions ont été corrigées pour examiner les éléments de résultat et accepter l’ordre des messages initial. Ces échecs initiaux sont conservés dans l’historique de travail, pas présentés comme des défauts applicatifs.
- Final ciblé : `tests/test_lot_b_rpg_authority_boundary.py` — 4 passés, 1 avertissement Starlette/httpx. La dernière exécution utilisait une base distincte `qa/runtime/lot-b-20261113/final.sqlite`.
- Suites serveur et déploiement utiles : `tests/test_talevyr_lot13.py tests/test_talevyr_lot13_deploy.py` — 23 passés, avec DB et fichiers de credentials de recette séparés.
- Interface/chargeur : `qa/test_table_ui.cjs` — 7 passés; `node --check` pour `play.js`, `table.js`, `memory-studio.js`; `bash -n qa/linux/Launch-LangSuite.sh`; dry-run Linux RPG et workbench; `git diff --check` réussis.
- Le Windows PowerShell n’est pas installé dans l’environnement; ce lanceur n’a pas été exécuté. Les parcours navigateur visuels ne font pas partie de ce lot.
- `qa/run_lot13_checks.py` n’a pas été exécuté : son runner agrège d’anciennes suites dont plusieurs appellent des routes RPG sans capacités et peuvent partager une DB fixe; le runner lui-même n’isole pas toutes les suites de frontière. Les tests ciblés et les suites d’intégration/déploiement ci-dessus sont exécutés dans des DB temporaires. Un test historique qui effacerait `/tmp/talevyr_lobby_characters.db` n’a pas été lancé.
- Aucune écriture ou lecture de secrets réels n’a été faite. Zéro appel fournisseur payant. Aucune modification, relance ou vérification nouvelle du processus actif.

### Suivi des lots

| Lot | Résultat attendu | Statut actuel | Preuve / dépendance | Prochaine action |
|---|---|---|---|---|
| A — résolution | Résultat, effet canonique et clôture cohérents pour l’acquisition partielle testée | Vérifié pour le cas ciblé; PR brouillon #3 en attente d’intégration | `d0dfb11` testé, rapport du lot A; non déployé | Intégrer avec B dans J, retester l’ensemble avant bascule |
| B — frontière RPG | Pas de lecture/écriture de campagne hors capacité; GraphWrite absent du profil RPG | Vérifié sur les surfaces listées et deux campagnes synthétiques | Tests ciblés ci-dessus; publication PR en cours | Intégration bornée dans J |
| J — intégration/exploitation | Intégrer A+B sans perte, identifier le code réellement servi, sauvegarder et contrôler la bascule | À venir; service actif inchangé | Origine exacte des modules du service non établie par ce lot | Lot J : intégrer les deux, vérifier sauvegarde, processus/modules chargés et reprise |

Les statuts des lots C–I ne sont pas modifiés par cette passe. Trace expurgée : `qa/artifacts/vps/2026-11-13-lot-b-authority.json`.

## Frontière d’autorité RPG — lot B, 13 novembre 2026

### Base, candidat et portée

- `origin/main` après fetch : `4575aca62a2c947ae356f4b50c4ccf352e05e436`. Travail isolé dans `/opt/Talevyr-lot-b`, branche `codex/lot-b-rpg-authority-2026-11-13`. Les autres worktrees, notamment `/opt/Talevyr`, `/opt/Talevyr-release` et `/opt/Talevyr-lot-a`, sont restés intacts. Le correctif A n’a pas été importé : aucune dépendance technique ne l’exige.
- SHA applicatif testé et committé : `67690715c97e367c6bd94f44d35d491a7c26be37`. Branche publiée; PR brouillon #4 : https://github.com/ThomasValbret/Talevyr/pull/4. Pas de merge ni déploiement. Le service actif n’a pas été modifié ou redémarré ; la provenance exacte de son code reste au lot J.
- Profil : `TALEVYR_SERVER_PROFILE=rpg`, sélectionné au lancement et inaccessible au client. Les seuls profils acceptés sont `rpg` et `workbench`; valeur invalide = échec de démarrage. Le défaut est `rpg`.
- Dans le processus de recette, `main`, `branch_demo.engine`, `branch_demo.router` et `branch_demo.memory_cluster` proviennent tous de `/opt/Talevyr-lot-b`. DB SQLite et credentials synthétiques séparés sous `qa/runtime/lot-b-20261113`.

### Routes et flux

| Surface | Profil RPG | Autorité / consommateur |
|---|---|---|
| `/healthz`, `/play`, `/table`, `/player`, studios, `/play-assets/*`, `/api/play/catalog`, options et compatibilité | Gardés | Pages et catalogue partagés. Création de campagne par `/api/play/bootstrap`; génération monde/campagne protégée par le contrôle admin existant. |
| `/api/play/sessions/{id}/lobby` | Gardée en lecture publique minimale | Pas de code de jonction/hôte ni briefing privé. |
| `POST .../lobby/join`, `POST .../authorize-manager` | Gardées | Respectivement code de jonction donnant une capacité siège, et code hôte donnant une capacité opérateur limitée à cette session. Testé avec succès et avec code invalide. |
| Routes `/api/play/sessions/{id}…` restantes : session/view/sync, flux SSE, chat/vote, personnages, commandes, mémoire, continuité, régie, événements canoniques, sauvegardes, restauration | Protégées deny-by-default avant le handler | Scopes capacité joueur/opérateur; vérification d’acteur/de siège aux routes d’écriture concernées. Le legacy trusted-local ne peut pas être activé en profil RPG. La mémoire de joueur est filtrée par visibilité/acteur avant résultat; les lectures ne persistent plus un dernier contexte privé global. |
| `/api/provider/settings/*` | Gardées | Contrôle `require_local_settings`; pas d’audit général des identités fournisseur dans B. |
| `GET/POST /api/projects*`, `GET/POST /api/sessions*`, `WS /api/ws/{id}`, `WS /api/ws/run/{id}`, `/api/artifacts*`, `/compile`, catch-all SPA GraphWrite | Non montés | Réservés au profil `workbench`. Le GET historique `/api/sessions` et la lecture projet renvoient 404 en RPG; le WS historique ne se connecte pas. Aucun faux 200 de page SPA ne masque ces API. |
| `/api/play/character/library`, `/api/play/library/{kind}` | Lecture partagée gardée; écriture protégée | Écritures exigent maintenant le jeton admin d’instance. Jeton hôte de campagne refusé. Ce n’est pas une autorisation par compte; contenus de bibliothèque restent globalement lisibles. |

L’ancien WS générique accepte encore la synchronisation d’un `workspaceTree` en profil workbench — comportement utile au builder, confirmé en sous-processus isolé — mais ce routeur n’existe pas en RPG. Le lanceur Linux associe `--surface-mode jdr` à `rpg` et `editor` à `workbench`; le lanceur Windows fait la même association. Compose sélectionne explicitement RPG. Les dry-runs Linux construisent les deux commandes correctement. Ils signalent que le worktree n’a pas son propre `.venv` et `client/node_modules`; ils ne prouvent donc pas l’installation réelle du lanceur. PowerShell n’est pas disponible. Le profil workbench a toutefois été effectivement démarré avec DB temporaire.

### Recette multi-campagnes

`tests/test_lot_b_rpg_authority_boundary.py` crée par les routes normales C1 (deux sièges A/B) et C2 (un siège), toutes dans la même base isolée. La fixture prépare uniquement des marqueurs de vérité synthétiques; les contrôles, routes, projections, commandes, recherches, flux et sauvegardes sont réels et non mockés.

- Visiteur : vues, sync, mémoire et flux de préparation refusés; chat sans capacité refusé; état métier et révision inchangés.
- A et B : chaque siège voit son briefing et ses résultats mémoire autorisés, pas ceux de l’autre ni le contenu GM-only. A ne peut pas lire la vue B, déclarer une commande comme B ou écrire sur le siège B. Son propre chat fonctionne.
- Campagnes : capacités de C1 refusées sur C2 alors que les identifiants C2 existent; aucune mémoire C2 depuis C1. Le siège et l’hôte C2 conservent leur accès.
- Hôte : le vrai code hôte émet une capacité opérateur, le code invalide échoue. L’hôte lit la régie, la mémoire de campagne et le flux de préparation; un joueur ne lit pas la régie. Le flux joueur donne les événements de table filtrés sans le marqueur de token brut.
- Sauvegarde : hôte C1 peut créer/lister/recharger son slot; le joueur ne peut ni lister ni créer de slot; l’hôte C1 ne peut pas traiter l’identifiant réel de C2 comme un slot de C1. Le chat de C1 persiste après rechargement.
- Parcours de jeu : `/play` reste HTTP 200; bootstrap, jonction, lecture de siège et chat autorisé fonctionnent. Les actions qui nécessiteraient un fournisseur n’ont pas été lancées.
- Atelier : un processus distinct en `workbench` crée projet et session, puis persiste un `workspaceTree` via le vrai WS générique avec Origin localhost. Une valeur de profil inconnue fait échouer le démarrage.

### Tests et limites

- Première recette ciblée : deux échecs d’assertions de test (recherche contenant son texte de requête dans les métadonnées; messages initiaux WS dans l’ordre `users` puis `init`). Assertions corrigées, sans changement de contrôle applicatif associé. Le premier choix d’interpréteur était également inadapté (venv du service sans pytest, pytest système sans FastAPI); la suite a été relancée dans `/tmp/talevyr-test-venv` avec dépendances déjà isolées.
- Résultat final après protection des bibliothèques : `tests/test_lot_b_rpg_authority_boundary.py`, 5 passés; un avertissement Starlette/httpx. Les parcours de sauvegarde/reprise des studios ont aussi été rejoués séparément : test world library v107 1 passé, test character roster v108 1 passé. `tests/test_talevyr_lot13.py tests/test_talevyr_lot13_deploy.py`, 23 passés. UI : `qa/test_table_ui.cjs`, 7 passés; syntaxe JS des quatre fichiers modifiés, syntaxe bash et `git diff --check` passés.
- Exécution complète de `tests/test_v107_multiplayer_worlds_and_character_studio.py`: 4 passés, 2 échecs initiaux conservés. `test_all_ai_table_can_bootstrap_without_humans_and_advance_turns` échoue dans le helper historique qui recharge `main`/`db` sans recharger `branch_demo.session_authority`, puis l’émission de capacité consulte une autre DB (`AuthorityNotFound`); cette suite lance bien le bootstrap puis échoue avant le tour et ne rapporte pas d’appel provider. `test_bootstrap_accepts_imported_character_rosters` envoie un roster avec un PJ alors que `humanPlayers=0`, rejet attendu 422. La sauvegarde world ciblée passe. Pour v108, la première reprise du test roster a exposé les deux incohérences de compteurs (0 humains puis 0 PJ IA malgré un roster de chaque); la fixture a été alignée sur 1/1, et la reprise ciblée passe. La suite v108 complète n’a pas été lancée.
- Le runner global `qa/run_lot13_checks.py` n’a pas été exécuté : il lance aussi des suites fournisseur (`provider_recovery`, connexions et réglages), écrit dans les artefacts Lot 13 partagés et ne fournit pas d’isolation DB globale. Il ne convient donc pas au mandat sans appel fournisseur et avec bases/artefacts isolés. Le test historique supprimant `/tmp/talevyr_lobby_characters.db` n’a pas été lancé. Le Windows PowerShell et le contrôle visuel navigateur ne sont pas exercés. La première route `/api/play/admin/configure` reste le bootstrap first-run existant; l’état configuré du serveur actif n’a pas été interrogé dans ce lot et devra être confirmé en J.
- Zéro appel fournisseur payant. Aucune modification ou relance du service, aucune ouverture réseau, aucune donnée de campagne réelle.
- La matrice B vérifie la frontière des campagnes, l’absence des surfaces GraphWrite génériques en RPG et la protection admin des mutations de bibliothèque globale. Elle ne refond pas l’identité par compte : les lectures de contenu partagé restent publiques, et la route de première configuration de l’admin demeure une étape d’initialisation à vérifier avant exposition du service.

### Suivi des lots

| Lot | Résultat attendu | Statut | Preuve / obstacle | Prochaine action |
|---|---|---|---|---|
| A — résolution | Cohérence mécanique/canonique/clôture pour l’acquisition partielle ciblée | Vérifié dans ce périmètre; PR brouillon #3 en attente d’intégration | SHA applicatif testé `d0dfb11` selon le rapport A; pas déployé | Intégrer avec B dans J, retester avant bascule |
| B — frontière RPG | Capacités appliquées aux campagnes; routes GraphWrite absentes du profil RPG | Vérifié pour campagnes, GraphWrite et écritures globales par admin; lecture bibliothèque partagée et initialisation admin restent explicites | Tests ciblés multi-campagnes, sauvegardes et profil workbench; `configure` actif à confirmer sur serveur | Intégration bornée dans J et confirmer que l’admin initial est déjà configuré |
| J — intégration/exploitation | Intégrer A+B et vérifier le code effectivement servi et la reprise | À venir, service actif inchangé | Modules chargés par le service non établis dans cette passe | Intégration/sauvegarde puis validation du processus et des données en J |

Statuts C–I inchangés. Trace expurgée : `qa/artifacts/vps/2026-11-13-lot-b-authority.json`.
## Lot A — clôture d’objectif liée à l’effet canonique — 13 novembre 2026

- **Base/code :** `origin/main` vérifié à `4575aca62a2c947ae356f4b50c4ccf352e05e436`. Candidat isolé dans `/opt/Talevyr-lot-a`, branche `codex/lot-a-resolution-2026-11-13`. SHA applicatif testé et livré sur la branche : `d0dfb11be332ff3257f98bdc37b4d77043ecb81d`. Aucun code intégré à `main` ou déployé dans cette passe.
- **Reproduction avant correction :** `qa/artifacts/vps/lot-a-partial-before.json` et `.log`. Le test `test_partial_seizure_at_full_acquisition_clock_requires_canonical_effect` passe par `/api/play/sessions/{id}/action`, le jet manuel public `/roll`, et l’adaptateur MJ simulé indisponible. Dans `graphwrite_edge`, `2d6` fixé à `[6, 2]` donne 8, bande `mixed`, progression `+1` et pression `+1`. L’objectif est explicitement d’acquérir le terminal de terrain détenu par le PNJ ; horloge `4/5`, scène `active`. L’effet de prise est proposé mais n’est pas appliqué : le validateur n’autorise `seize` que pour `success`, `critical success` ou `strong success`, et le repli de prise ne s’applique pas à `mixed success`. Malgré cela, le code générique portait la progression à `5/5`, annonçait la réussite et passait la scène à `resolved` ; l’objet et son propriétaire restaient au PNJ. Le premier relevé n’avait pas capturé la révision d’autorité avant action ni la progression finale complète de l’acteur ; ces deux valeurs ne sont donc pas affirmées pour l’avant-correction. Le code prévoyait une prime de clôture de scène de 2 XP, mais sa valeur finale n’a pas été mesurée dans cette trace.
- **Cause et changement :** la clôture favorable dépendait du seul compteur de scène. Quand une tentative de saisie liée à un objectif d’acquisition atteint la fin de l’horloge, le moteur vérifie désormais l’effet de possession canonique attendu, y compris l’identité de l’instance. Sans détenteur PJ validé, il conserve les gains partiels de progression/pression, garde la scène active et expose `canonical_acquisition_not_established` avec une explication dans la projection joueur. Une mutation canonique validée permet toujours la clôture.
- **Après correction :** `qa/artifacts/vps/lot-a-partial-after.json`. Même résultat mécanique et même absence d’effet canonique ; progression `5/5`, pression `1`, détenteur et propriétaire toujours PNJ, scène `active`. L’XP d’action est conservée, la récompense supplémentaire de scène résolue ne l’est pas. Le joueur voit le statut ouvert et le motif. Le rejeu du même `X-Command-Id` ne modifie ni inventaire, progression, pression ou historique canonique. Les routes authentifiées `/save` et `/load-slot` conservent jet 8, état ouvert et inventaires.
- **Contrôles voisins :** variante `mixed success` non liée à une acquisition conserve `+1` progression et `+1` pression et peut résoudre normalement une scène ; test existant de réussite nette valide la saisie canonique, conserve le propriétaire, clôture et reprend après persistance ; test existant d’échec/refus conserve les possessions. La suite `tests/test_talevyr_vps_regressions.py` passe **69 tests**. `git diff --check` passe. Trace et logs de ces contrôles sont dans `qa/artifacts/vps/lot-a-*`.
- **Environnement de test :** le test vérifie que `main`, `branch_demo.engine`, `router`, `state_changes` et `canonical_consequences` sont chargés depuis `/opt/Talevyr-lot-a`. `DB_PATH` était fixé avant les imports et pointait vers `qa/runtime/lot-a-20261113`; le virtualenv du service n’a pas été modifié. Une dépendance pytest/httpx de recette a été installée uniquement sous ce répertoire temporaire.
- **Dépenses / exploitation :** zéro appel fournisseur payant ; fournisseur MJ simulé. Aucun changement ni redémarrage du service actif. L’origine et le SHA des modules déjà chargés par le processus actif restent **non établis** : l’interpréteur `/opt/Talevyr/.venv` ne prouve pas la provenance des sources Python. Cette incertitude est suivie au lot J ; ne pas la présenter comme une vérification du code servi.
- **État A : vérifié pour le contrat ciblé**, sur le candidat local uniquement. Cette preuve couvre le cas partiel 8/5, le refus de fermeture sans effet canonique, le maintien de partial success jouable ailleurs, l’idempotence et la sauvegarde/reprise. Elle ne prétend pas qualifier tous les types d’objectifs, profils de règles ou parties avec fournisseur réel.
- **État J : provenance de la version active à établir avant une prochaine mise en service.** Aucun déploiement n’était prévu ici ; le service reste inchangé. Les autres lots ne sont pas réévalués dans cette passe.
- **Prochaine action recommandée :** B — tester la frontière d’autorité des surfaces RPG montées dans l’application, sur campagnes synthétiques isolées ; garder J comme précondition d’exploitation distincte avant tout futur déploiement.

## Lot J — candidat intégré A+B — 15 novembre 2026

- **Assemblage :** branche `codex/lot-j-integration-2026-11-15`, base `4575aca62a2c947ae356f4b50c4ccf352e05e436`. Le candidat conserve les commits B `c6c7a00`, `15df385`, `92e6701`, `6769071`, `9c46c4e` et intègre le correctif applicatif A `d0dfb11` comme commit `1ddd1f5`; le conflit sur `VPS_STATUS.md` a été résolu en gardant les deux rapports. `branch_demo/engine.py` s’est assemblé automatiquement.
- **Recette A+B sur le même contenu :** SHA testé `1ddd1f5`. `tests/test_talevyr_vps_regressions.py::test_partial_seizure_at_full_acquisition_clock_requires_canonical_effect` passe (1). Le premier essai combiné a échoué avant le scénario A parce que son helper demandait l’avancement avec le seul code manager; le helper utilise maintenant l’échange `/authorize-manager` et la capacité opérateur de B. Le rejeu réussit.
- **Contrôles B et parcours permis :** `tests/test_lot_b_rpg_authority_boundary.py` passe (5), profil `rpg`. Cela inclut les deux campagnes isolées, refus sans mutation, vues/mémoires/flux filtrés, sauvegarde et reprise de l’hôte, ainsi que le bootstrap/join/chat permis. Le sous-processus `workbench` vérifie toujours le builder et son WebSocket générique. Les tests vérifient l’origine du point d’entrée `main` et des modules importés dans `/opt/Talevyr-lot-j`.
- **Isolation :** DB A sous `qa/runtime/lot-j-20261115/a.sqlite`; DB et artefacts B sous `qa/runtime/lot-j-20261115/b`. Le test B accepte maintenant `TALEVYR_TEST_RUNTIME_DIR` afin de ne pas effacer ou réutiliser les preuves de son lot historique. Les tests emploient l’environnement isolé `/tmp/talevyr-test-venv`; aucun module du service n’est invoqué comme source de test.
- **Limites :** qualification ciblée d’intégration, pas une qualification de production complète. Les routes et campagnes utilisent des données synthétiques; zéro appel fournisseur payant. L’origine/SHA des modules déjà chargés par le service et l’état actif de l’initialisation admin restent non établis. Aucun service, processus ou jeu réel n’a été modifié, redémarré ou déployé.
- **États réconciliés :** A vérifié dans son périmètre ciblé; B vérifié dans la matrice documentée; J candidat intégré et vérifié par recette attribuable au SHA commun `1ddd1f5`, local uniquement. La bascule d’exploitation reste distincte et n’est pas revendiquée.
- **Trace :** `qa/artifacts/vps/2026-11-15-lot-j-integration.json`.

La prochaine étape est la revue/intégration du candidat A+B, puis une qualification d’exploitation séparée avant toute bascule; confirmer en particulier la provenance des modules du service et l’initialisation admin. Aucun obstacle à la recette locale restante n’est constaté.

## Lot D — préparation durable et première action — 15 novembre 2026

Base J `b6536cbbc3e87497eb45bb72d32feb75c34f9701`; branche `codex/lot-d-campagne-reprise-2026-11-15`. SHA applicatif et recette testés : `ea3646ee5bb25de7fc66fc41d5746636161e7c95`. A/B restent inclus via J, leur qualification ciblée conservée. J reste candidat intégré vérifié; revue/fusion et exploitation suivies séparément.

Défaut reproduit sur J avec la même recette : le checkpoint scenario_plan est remplacé après récupération fournisseur (échec conservé dans `qa/artifacts/vps/lot-d/before-checkpoint-regression.log`). Correction minimale : persistance stricte après chaque étape, avant l'appel suivant; conservation des artefacts effectApplied lors du retry. Les reçus additionnels executionStatus/retryPolicy décrivent un appel en cours sans résultat enregistré comme incertain. Aucun format existant retiré; les tâches sans ces champs restent acceptées (création et première reprise du brouillon dans la recette).

Recette : `/tmp/talevyr-test-venv/bin/python qa/lot_d_recipe.py /tmp/talevyr-d-repertoire-neuf`. Config DB, credentials et profil RPG avant imports; origine main/engine/router/memory_cluster contrôlée dans chaque processus. Fournisseurs externes seuls doublés. Campagne française, un humain, vote désactivé, biographie confirmée via la route siège; identité des acteurs, biographie et configuration contrôlées après reprise.

Étapes existantes : world_context, rules_context, scenario_plan, npc_and_cast, memory_seed, opening_frame et tâches de raccordement du runtime selon les spécifications existantes. Les artefacts validés sont conservés dans preparationArtifacts.tasks, les statuts dans asyncPreparation.tasks, et l'ensemble dans le workspace SQLite de la campagne. Aucune migration générale.

Frontière A : erreur fournisseur de distribution, statut blocked_recoverable, cause française dans failureReason; l'hôte reprend par provider/recover. Frontière B : nouveau processus de récupération, interruption réelle (code 73) dans le fournisseur d'ouverture après enregistrement du plan et de la distribution; troisième processus relit la même DB et finit par preparation/tick. Plan appelé une fois, distribution deux fois (un échec + une réussite); ouverture deux appels (un interrompu sans résultat, un réussi). La répétition du tick terminé ne refait pas les étapes. Aucune promesse d'absence de coût ou d'exécution fournisseur exactement une fois.

Première action normale : « Je me repose un moment pour reprendre mon souffle. » Résolution automatique existante, tour avancé, historique et projection joueur contrôlés. Même X-Command-Id rejoué : état strictement identique. Sauvegarde puis load-slot : historique et biographie conservés. Tick sans capacité valable refusé sans mutation; accès joueur légitime et lecture extérieure refusée vérifiés. L'API française permet de lire attente/échec et de reprendre; aucun rendu visuel navigateur revendiqué.

Résultats : recette trois processus réussie sur le SHA ci-dessus; A ciblé 1 passé; B 5 passés; diff-check réussi. Logs et compteurs expurgés dans `qa/artifacts/vps/lot-d/`. Aucun fournisseur payant, service actif et worktrees A/B/J préservés. Limites : pas de fournisseur réel, pas de validation exhaustive des options du mode simple, des biographies ou des campagnes historiques. Suite recommandée E : conséquence persistante selon fiche/vécu/choix; aucun obstacle découvert imposant de changer cet ordre. Qualification fournisseur et exploitation demeurent distinctes.

Livraison D : PR brouillon https://github.com/ThomasValbret/Talevyr/pull/5, ciblant la branche J. Branche poussée; diff D seul contre J disponible par `git diff b6536cb codex/lot-d-campagne-reprise-2026-11-15`. Patch local supplémentaire : `/tmp/talevyr-lot-d.patch`.

## Lot E — fiche, vécu et choix persistants — 15 novembre 2026

Base D `fef6c5d` (D applicatif `ea3646e`, J et A+B inclus). Branche `codex/lot-e-fiche-vecu-choix-2026-11-15`; SHA applicatif et recette testés `0e77795d864062fa9c586899b4d6af7e2324884c`. Les changements depuis le SHA D testé étaient uniquement ses rapports et artefacts. D reste vérifié dans son périmètre; revue/fusion et exploitation des candidats demeurent distinctes.

Contrat préalable, valeurs observées et reçus : `qa/artifacts/vps/lot-e/CONTRACT.md`, `result.json`, réponses et contextes fournisseur, logs A/B/D et trace avant correction. Recette : `/tmp/talevyr-test-venv/bin/python qa/lot_e_recipe.py /tmp/talevyr-e-repertoire-neuf`.

| Facteur | État commun / variation | Attendu et observé | Après sauvegarde/reprise |
|---|---|---|---|
| Fiche | Même scène/intention/passé, formation combat 0 / 3; dés bruts 3+3 | Total 6 / 9; échec / partiel; progression 0 / +1, événement action_resolved | Nouveau processus : même avantage au jet suivant et progression 0 / +1 |
| Vécu | Même fiche, promesse canonique au coût élevé validé MJ; statut accompli / rompu | Confiance +2 / -2; défense sociale -1 / +1; marge +1 / -1; progression +1 / 0 | Même différence mécanique au nouvel échange après reprise |
| Choix | Même clef, même PNJ et proposition fournisseur; prêter / donner | Détenteur PNJ dans les deux; propriétaire PJ / PNJ | Même proposition de restitution : prêt rendu au PJ, don refusé sans mutation de possession |

Vécu : le handler public canonical-consequences, protégé par capacité opérateur et commande idempotente, établit l'engagement puis sa transition et les événements. Les audiences limitent le fait à Alice/Aster; témoin Alice seule : le PNJ n'a pas la clé du fait dans actorBeliefRuntime et reste à défense 0 initialement. Il ne reçoit pas la confiance d'un événement ignoré. Le coût élevé est une adjudication opérateur synthétique, pas une auto-déclaration d'un fournisseur. Les réponses fournisseur ne choisissent pas les issues selon la variante.

Correction générale minimale dans `_build_social_resolution_frame` : guarded/strained ne masque plus trust>=2. Échec avant correction conservé dans before.json : première défense -1, puis +1 après posture prudente malgré trust=2. Après correction, -1 subsiste. Hostilité explicite et confiance négative gardent priorité. Fiche et possession fonctionnaient déjà et sont conservées.

Responsabilités exercées : character_rules/rule_systems et commandes action/roll pour la fiche; canonical_consequences + temporal_memory + character_development puis cadre d'opposition du moteur pour le vécu; table_intents + state_changes, ledger de possession, projection et sauvegarde/load-slot pour le choix. Les dés bruts sont interceptés au RNG : 4 tirages par action combat (validation de formule incluse), 6 pour opposition sociale, tous de valeur 3; zéro pour les transferts. Aucun total final imposé. Les deux commandes humaines action puis roll sont distinctes.

Six exécutions principales et un témoin, chacun avec processus d'action puis nouveau processus de reprise sur la même base isolée; checkpoints et contrôles d'autorité ne sont pas mockés. Origine des modules vérifiée dans `/opt/Talevyr-lot-e`. Rejeu des commandes sans double effet; acteur extérieur sans capacité refusé sans mutation. Sauvegarde/reprise conserve lastResolution et ledger exactement. Les projections joueur sont lues après la suite jouée; les traces techniques sont conservées hors interface. Limites : recette console/API, pas de rendu navigateur; situations initiales normalisées, pas de création complète D répétée; aucune qualification d'un raisonnement fournisseur réel.

Validation sur le contenu testé : E réussi; A ciblé 1 passé; B 5 passés; D trois processus réussi; diff-check réussi. Aucun appel fournisseur payant ni modification/redémarrage du service; worktrees antérieurs préservés. Prochaine priorité : courte revue/intégration D+E, sans démarrer cette tâche dans E. F reste indépendant si l'intégration attend un accès ou une décision.

Livraison E : PR brouillon https://github.com/ThomasValbret/Talevyr/pull/6, ciblant D (PR #5 laissée intacte). Branche poussée; patch limité à E contre `fef6c5d` : `/tmp/talevyr-lot-e.patch`. Aucun lot suivant engagé.

## Revue cumulative A+B+D+E avant fusion — 15 novembre 2026

Main distant relu : `4575aca62a2c947ae356f4b50c4ccf352e05e436`. Candidat E conservé (tête avant revue `737abdb8a74b88711f70ca7fee8ce78285f8a991`); J `b6536cb` et D `fef6c5de53b824015015ff0a523bad84d4cc0066` sont ses ancêtres. Le delta du D testé `ea3646e` vers cette tête D ne contient que six fichiers de documentation/artefacts; aucune modification de code ni de recette. Le delta du E testé `0e77795` vers sa tête ne change pas non plus les fichiers applicatifs et recettes. Le main distant n'a pas avancé : aucun assemblage ni conflit supplémentaire.

Relecture cumulative : A conserve le contrôle de possession canonique avant clôture; B retire réellement les surfaces génériques en RPG et applique les capacités aux routes/flux/mémoires/bibliothèques, avec profil workbench distinct. D écrit l'issue incertaine avant l'étape puis le checkpoint validé avant la suivante; la récupération ne supprime que les artefacts inachevés. Les biographies et choix confirmés ne sont pas reconstruits par ce changement. E maintient la confiance pertinente face à guarded/strained; l'hostilité explicite et les valeurs négatives conservent priorité. Aucun changement de scope ni d'audience ne vient de l'ajustement social; le témoin de vécu inconnu reste couvert par E. Aucun branchement applicatif nouveau lié à Aster, un scénario ou un identifiant de fixture.

Preuves réutilisées sur le contenu applicatif inchangé `0e77795` : E six parcours + témoin avec reprise en nouveau processus; A 1 passé; B 5 passés; D trois processus réussi (artefacts `qa/artifacts/vps/lot-e/`). Revue des branches directement modifiées : ajout unique `tests/test_integration_social_precedence.py`, 5 passés, couvrant confiance positive + guarded/strained, stance hostile, attitude hostile du PNJ, confiance négative + warm. Aucune nouvelle correction applicative. Base, fichiers, commandes et limites : `qa/artifacts/vps/integration-2026-11-15/review.json` et log associé. La précision documentaire finale de A `3145627` et son nettoyage de log sont également repris, sans changement métier.

Contrôle du contenu : aucun fichier runtime/base/clé ajouté, aucune signature de secret fournisseur/GitHub ou clé privée détectée dans les fichiers du delta. Les artefacts sont synthétiques. Aucun workflow Actions ni webhook déclaré dans le dépôt; main déclaré non protégé par l'API branches, sans contexte de contrôle requis. Les endpoints protection/rulesets sont limités par le plan GitHub; check-runs est limité par les permissions du jeton. La fusion doit passer par l'API normale de PR sans modification des protections. PR #6 est la voie cumulative retenue vers main, en conservant les branches sources. PR #3/#4/#5 sont absorbables si #6 est fusionnée; aucun travail applicatif distinct n'y demeure après reprise de la précision documentaire A.

État à ce point : relecture et contrôles terminés, PR cumulative préparée pour fusion; le SHA effectif et le résultat final de fusion sont à relever via PR #6. Ce journal pré-fusion ne prétend pas constater un événement futur. Aucun déploiement, redémarrage, migration, appel fournisseur payant ou changement des données/checkouts de production. Les limites fournisseur réel, navigateur et exploitation restent celles des lots. Prochain chantier possible F, non commencé ici.

## Lot F — lieux partagés web/console — 15 novembre 2026

Base distante confirmée : `229307f4cd907816d56d25e4f5115563a8e35db7`, fusion cumulative #6 A+B+D+E (arbres identiques au candidat relu `6bacb30`). Branche isolée `codex/lot-f-lieux-web-console-2026-11-15`; SHA applicatif et recette testés `2d5736e412859202600fd3feeab3c33053e20908`. Aucun changement du checkout principal ni de release.

PR #2 retrouvée ouverte en brouillon à `fa833b28362978e21e09b0a6db16b6fc0547b9d7`. Reprise sélective de la séparation des libellés et styles table.js/table-ui.js, avec quatre exemples JS adaptés. Le calcul client des lieux est remplacé par le contrat serveur commun; les anciennes captures ne sont pas importées comme preuves F. Source et worktree historiques conservés. Une nouvelle PR F vers main remplace ce support ancien sans écraser les fichiers récents d'autorité/flux.

Contrat exact défini avant rendu : `qa/artifacts/vps/lot-f/CONTRACT.md`. `view.locations.playerLocation` = currentLocation du personnage du siège; `sceneLocation` = scene.location canonique avant l'adaptation historique de state.scene; `lastPassage` = cadre lastTransition avec publicText non vide affichable par la projection publique. Il s'agit du dernier passage inter-scène enregistré, pas du dernier déplacement. recorded=false = aucun passage affichable; recorded=true + location=null = passage au lieu inconnu. Aucun repli des inconnus sur la scène. Le legacy state.scene.location reste actor-scoped pour ses autres consommateurs identifiés; web et console utilisent désormais exclusivement locations pour ces libellés. Les positions des autres humains sont retirées des fiches projetées.

| Cas | Attendu | Observé console/API/web |
|---|---|---|
| Trois lieux | Position Cour des archives, scène Salle de débriefing, passage Atelier des cartes | Trois sources et libellés distincts dans l'API servie, la CLI /voir et le DOM réel |
| Données absentes | Position inconnue; passage inconnu distinct de passage absent; scène inconnue sans fallback | Null/recorded conservés; libellés français vérifiés dans console et DOM |
| Déplacement | Déplacement accepté change la position; passage historique inchangé | Arrivée au Moulin validée par le moteur; dernier passage reste Atelier des cartes |
| Refus et narration | Aucun déplacement par simple mention ou proposition non validée | Position et passage conservés; refus sans avancement du tour |
| Sièges/audience | Alice et Bob voient leur position; position privée Bob absente d'Alice | Deux capacités légitimes; marqueur CHAMBRE_PRIVEE_B absent de la projection Alice; sorties console distinctes |
| Réponse tardive | Ancienne projection non affichée comme celle du nouveau siège | Réponse HTTP Alice retenue; capacité Bob provisionnée par le vrai join réabsorbée via les chemins client; attente puis projection Bob, réponse Alice ignorée |
| Reprise | Même sens et valeurs après nouveau serveur et load-slot | Mouvement et passage conservés dans la même base isolée; labels console relus |
| Lecture idle | Aucun changement persistant, tour, position ou appel fournisseur | Workspace SQLite strictement identique avant/après rafraîchissements et lectures console |

Provenance contrôlée main/engine/router dans `/opt/Talevyr-lot-f`; DB/credentials isolés avant imports. La CLI console est exécutée en sous-processus via HTTP réel, sans remplacement de display; Chromium sert le vrai HTML/assets et vérifie les DOM. Le test de reconnexion utilise une capacité Bob obtenue légitimement au setup; il ne désactive aucun contrôle serveur. Fournisseurs seuls doublés pour les propositions de mouvement; le moteur, la validation, l'autorité et la persistance restent réels.

Preuve du défaut main : before-main.json exécute son vrai display sur le même snapshot synthétique et relève le seul « Lieu » ambigu. Correction F : projection explicite, continuité calculée avant adaptation acteur, raccordement console et libellés PR #2 adaptés, invalidation des réponses d'ancien siège. Aucun renommage global ni modification du moteur de déplacement.

Validation : recette F réussie sur `2d5736e`, 21 contrôles JS (lieux, brouillon, dés en attente, double soumission et révisions), A ciblé 1 passé et B 5 passés. Aucun changement de préparation/checkpoint ou d'opposition sociale nécessitant de rejouer D/E. Captures Chromium bureau 1280x900 inspectées; mobile non qualifié. Commande : `/tmp/talevyr-test-venv/bin/python qa/lot_f_recipe.py /tmp/talevyr-f-repertoire-neuf`; outillage navigateur déjà présent, aucune nouvelle infrastructure installée. Traces, sorties et captures : `qa/artifacts/vps/lot-f/`.

Relecture et contrôles F terminés, fusion normale vers main demandée via PR F après vérification de sa tête/base et des automatismes. Main n'a déclaré ni workflow Actions ni webhook; branche non protégée et aucun contexte requis selon l'API. Le résultat effectif de fusion est à relever sur la PR retenue. Aucun déploiement, redémarrage du service, migration ou appel fournisseur payant. Les limites d'exploitation et de fournisseur réel demeurent séparées. Prochaine priorité après ce petit lot : qualification bornée version/profil/admin/bascule-retour, puis recette fournisseur réelle avec budget établi; ces travaux ne sont pas démarrés ici.

Livraison F : PR https://github.com/ThomasValbret/Talevyr/pull/7 vers main; PR #2 fermée comme remplacée, tête source fa833b2 préservée. Dernier contenu applicatif et recette testés `2d5736e412859202600fd3feeab3c33053e20908`; commits suivants de preuves/liens uniquement. La vérification finale inclut aussi l'état « Aucun passage enregistré » dans le web, explicitement distinct de « Lieu inconnu ». Patch F seul : `/tmp/talevyr-lot-f.patch`. Le résultat de fusion et son SHA seront consignés sur la PR #7.

## Lot J exploitation — release qualifiée, bascule préparée — 15 novembre 2026

### État vivant et limites

Le service actif est resté PID `2944223`, root/root, démarré le 12 novembre à 10:22:22 UTC, NRestarts=0, un processus Uvicorn sans enfant worker. Unité `/etc/systemd/system/talevyr.service`, aucune surcharge; commande `/opt/Talevyr/.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000`, cwd `/opt/Talevyr-release`, interpréteur réel `/usr/bin/python3.14`. Le descripteur de la base `/opt/Talevyr/db/langgraph_builder.db` a été observé pendant des lectures health. HOME/DB_PATH sont déclarés; aucun PYTHONPATH, profil explicite ou secret fournisseur dans l'environnement relevé. Aucun pth ni installation éditable applicative détectés dans le venv. Ces éléments ne prouvent pas le SHA backend en mémoire : aucune injection, import contre la base active, relance ou instrumentation du processus n'a été effectuée. Health annonce seulement lot13. OpenAPI vivant monte encore `/api/sessions`; les ressources table.js servies correspondent aux fichiers du checkout release observé sur disque.

Sur disque, release est propre à `4575aca`; le checkout principal a 1501 fichiers suivis modifiés, dont 1495 uniquement en mode et six captures PNG en contenu. Aucun correctif Python/JS non commité découvert dans ces différences. Les secrets non suivis et qa/runtime sont préservés, non lus/absorbés. Ces modes/captures ne sont pas repris dans la release Git. Le code source plus récent intégré sur main reste distinct du code vivant opaque.

Caddy runtime a été consulté sans changement : upstreams 8797/8777/8630, aucun raccordement direct 8000; un parcours public indirect vers Talevyr n'est pas attesté. L'instance nouvelle et la procédure sont qualifiées par loopback/tunnel SSH, en conservant le listener 8000, sans changement de proxy ou nouvelle exposition. L'admin active répond configured=false/delegateCount=0; aucun bootstrap/reset production n'a été fait.

### Artefacts figés, données et accès

Application candidate épinglée `a01c4d9140fff3d9e6b718f477be28db13cf4400` : `/opt/talevyr-releases/a01c4d9-j20261115/`. Repli reconstruit `229307f4cd907816d56d25e4f5115563a8e35db7` : `/opt/talevyr-releases/229307f-j20261115/`, A+B+D+E sans F. Chaque répertoire contient app/source.tar/manifest.json et son propre venv créé à son emplacement final. Python 3.14.4, dépendances de l'environnement actif verrouillées et réinstallées depuis les roues locales; venv actif non modifié. Code applicatif et ressources issus de l'archive Git, fichiers RO, empreintes contrôlées; données configurées hors code.

Le lanceur contrôlé est une couche d'exploitation distincte, empreinte consignée : il vérifie fichiers/deps, configure les racines avant main et importe le vrai main.app. Le processus servant réellement écrit une identité privée (PID, SHA/arbre, origines et empreintes main/engine/router/memory/DB/admin). PIDs candidats/repli réconciliés avec systemd, un worker, profil RPG explicite. Aucun diagnostic de chemins/secrets n'est exposé par HTTP. Les scripts exécutés lors de la répétition complète sont au commit `941158e7c4a30158d46ea3432b701476f0ccb660`; seules documentation et preuves suivent. Le code applicatif qualifié reste a01c4d9, pas le SHA des outils.

Sauvegarde initiale API SQLite en ligne et fichiers annexes : `/var/backups/talevyr/j-20261115/online-preparation-sealed/`, 22 fichiers dont DB ~228 Mo. Le jeu en ligne est cohérent pour SQLite; les fichiers ont été stables pendant copie, sans revendication d'instantané global. La future sauvegarde finale est prise après arrêt du writer et suspension des éditions annexes. Archives privées root, hors dépôt/tmp; intégrité et empreintes vérifiées sur restauration. Administration/état serveur voisins de DB, credentials/réglages hôte, bibliothèque utilisateur et registre couverts; code Git et configuration de lancement séparés. Une sauvegarde locale ne couvre pas la perte du VPS.

Les copies restent sous `/var/lib/talevyr-j-20261115/` (0700), avec leurs secrets hors Git. Sorties fournisseurs bloquées avant imports main et connexions sortantes du processus refusées; aucun timer/synchroniseur nouveau. Unités de recette root comme prévu, code/système RO, écritures uniquement dans copie, anciens checkouts et /root masqués. Admin initialisée sur copie par configure/login normaux, secret dans un fichier 0600, login répété sans reset. Si admin déjà configurée, aucun nouvel admin et secret existant requis. Les 85 lignes originales de capacités sont restées inchangées; aucun siège ancien libéré pour fabriquer l'essai. Accès hôte testé sur campagne restaurée via son code légitime; accès joueur testé via une campagne synthétique distincte dans la DB restaurée; refus visiteur/inter-campagne et routes génériques 404 constatés.

### Reprise, commande et retour arrière

Campagne restaurée : identifiants, biographies, positions et tour comparés au snapshot SQL, view.locations vérifié, ressources HTTP empreintées contre manifeste. Réglage de rythme à 75 appliqué une fois (une révision) malgré rejeu de même commande, sauvegarde puis redémarrage réel de l'instance de recette, joueur encore autorisé et load-slot conservant l'état. Schema SQL inchangé : même empreinte, 17 objets et user_version=0.

La séquence exacte des outils de bascule a ensuite été répétée sur une autre copie : stage sur port séparé, contrôle 75→120, publication de recette, repli de code puis restauration. Le repli qualifié reprend les données post-candidat et garde 120. La restauration du jeu antérieur retrouve 75 et perd donc explicitement l'écriture 120. Les états postérieurs sont préservés avant remplacement; aucune restauration en place ou promesse de rollback sans perte. Les deux versions conservent B et l'accès opérateur; F manque dans le repli, différence connue et acceptée pour la procédure. Toutes les unités de recette créées ont été arrêtées après preuve; service actif inchangé.

Un défaut d'outillage a été conservé : lecture SQLite ordinaire d'une sauvegarde fermée créant des -wal/-shm, détectés par le contrôle strict du manifeste. Les fichiers attendus étaient intacts; premier jeu préservé, jeu scellé reconstitué par empreintes, lecture d'intégrité fermée corrigée en mode=ro&immutable=1. L'API backup en ligne reste utilisée pour la base active, jamais immutable sur le live. Trois tests ciblés passent : WAL engagé capturé sans checkpoint source, contrôle immuable sans sidecars, altération refusée, revendication quiescent refusée si unité active (les deux premiers contrôles sont réunis dans un test). Les erreurs de fixture 47 secondes non supportées et code HTTP de refus attendu ont été corrigées dans la recette sans changer le moteur ou ses assertions d'autorité.

### Procédure prête et durée

Runbook : `deploy/vps/RUNBOOK.md`; outils figés `/opt/talevyr-operations/j20261115-qualified/`; plan privé `/var/lib/talevyr-j-20261115/production-plan.json`; prévisualisations de surcharge/config dans `prepared-production/`. Source, candidat, repli, ports et chemins non secrets sont résolus. Préflight production exécuté en lecture seule; aucun --execute --production lancé. Stage ferme 8000 et valide sur 18020; publish seul installe la surcharge préparée et rouvre 8000 après validation. Retour code et restauration explicitement préparés, préservation des données postérieures avant toute récupération. Le mot de passe production passe par fichier privé/canal SSH; aucun token ou secret dans le rapport.

Dernière répétition des scripts figés : stage 2,72 s, publication 1,99 s, repli 6,54 s, restauration 11,21 s. Sauvegarde initiale 3,09 s; sauvegardes chaudes 0,25–0,62 s; restart→health 1,11 s. Estimation d'interruption production 30–90 s plus validation humaine non bornée, distincte des mesures (grâce d'arrêt jusqu'à 30 s, sauvegarde/copie, deux démarrages et probes). Aucun downtime production mesuré puisqu'aucune bascule n'a eu lieu.

Preuves expurgées : `qa/artifacts/vps/lot-j-ops/result.json`, `attempts.json`, `tools-tests.log`. Manifestes complets, secrets, données et fichiers de reprise restent sur VPS uniquement. Branche `codex/lot-j-exploitation-2026-11-15`; scripts/supports de préparation uniquement, aucun changement applicatif A–F ni qualification générale répétée. Zéro appel fournisseur payant. Limites : backend vivant exact inconnu, chemin public indirect non attesté, pas de protection contre perte du disque par la seule sauvegarde locale; fournisseurs réels et mobile non qualifiés. La décision d'exécuter la bascule reste à prendre; la recette fournisseur avec budget établi reste ultérieure.

Livraison de la préparation J : PR https://github.com/ThomasValbret/Talevyr/pull/8. Les outils fonctionnels sont identiques au SHA testé 941158e; seuls rapports/liens suivent. Bundles et préflight privé prêts à utiliser, aucune opération production exécutée. Après toutes les répétitions, unité active byte-identique et sans surcharge, même PID/démarrage/NRestarts=0; administration active toujours non initialisée; base active toujours 11 sessions, 85 capacités et zéro commande de recette J. La fusion des outils n'est pas une bascule.


### Repli final retenu après relecture de sécurité

Le premier repli 229307f reste archivé comme essai de compatibilité, mais **n'est pas retenu pour la bascule** : il est antérieur au filtre F des positions des autres sièges. Repli final `b01783db6bcdd07b6d3d269c9b5e7764325eddb1`, release `/opt/talevyr-releases/b01783d-j20261115/`. Son backend, main.py et console sont identiques à ceux du candidat a01c4d9; la seule différence applicative est trois lignes du dernier rendu web d'absence de passage. Il conserve donc A+B+D+E, le contrat F et ses protections d'audience. Le probe exige désormais view.locations aussi pour le repli et refuse un rollback qui perdrait ce contrat.

La séquence stage/publication/repli/restauration a été répétée sur nouvelle copie avec ce repli final : contrôle 75→120, repli 120, restauration 75, intégrité et accès conservés. Un contrôle supplémentaire sur deux sièges légitimes du repli en processus réel confirme que chaque position privée n'est visible que par son siège; aucune projection simulée. Les previews et le plan production sont actualisés vers b01783d. Les anciens artefacts/répertoires 229307f sont conservés pour historique, non sélectionnés. Le bundle opérationnel final est `/opt/talevyr-operations/j20261115-f-safe/`; il remplace les chemins de bundles précédents dans les commandes du runbook. Aucun changement applicatif au candidat a01c4d9 ni bascule de talevyr.service.

Le repli final b01783d a également passé le contrôle d'audience en deux sièges par les handlers réels, sur nouvelle campagne synthétique de copie, positions privées distinctes et redémarrage réel. Backend/main/console identiques au candidat vérifiés par diff Git; seule l'absence de trois lignes de rendu web final distingue le code applicatif. Il ne prétend donc pas résoudre une régression backend commune. Les scripts fonctionnels finaux sont qualifiés au commit `28474accae8a061fd1812a8610d120c00ebcadfb`; les commits suivants portent uniquement les preuves/documentation. Dernières durées de la séquence retenue : stage 2,98 s, publication 2,08 s, repli 5,54 s et restauration 9,56 s. Le plan production est toujours passé seulement par preflight, aucune exécution production. Les unités de recette sont arrêtées.

Fusion de l'outillage J via PR #8 : main `1a20cdaceddbbd7cee02d1b650b54d3a05457e9e`, arbre identique au candidat documentaire `4b54b3c14510747d523577c692a67d0b12c2f1ab`. Release applicative toujours a01c4d9. Correction documentaire de deux mentions résiduelles du runbook : le repli retenu conserve bien F et les durées retenues sont celles de la dernière répétition. Aucun changement de scripts ou de qualification nécessaire.
