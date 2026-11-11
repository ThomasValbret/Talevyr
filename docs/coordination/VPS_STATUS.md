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
