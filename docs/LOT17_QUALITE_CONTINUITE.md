# Lot 17 — qualité du scénario et continuité

## Périmètre et provenance

Base `9207896732902ba1b84ddb60f999d5337cf0eef2`, worktree isolé `/opt/Talevyr-lot17`, branche `codex/lot17-qualite-continuite`. Contrat fixé avant génération dans [LOT17_QUALIFICATION_CONTRACT.md](LOT17_QUALIFICATION_CONTRACT.md). Candidat applicatif commun : `3b1c5530327ee6a9edb458c2ca50347ae14b0f0f`. Les commits de preuves ultérieurs ne changent pas son application. Intégration et publication effectives : voir `qa/artifacts/vps/lot17/publication.json` lorsqu'il est présent ; aucune fusion ou publication ne se déduit de ce paragraphe.

Une **nouvelle campagne réelle**, « Le banc des trois eaux », en français/fantasy, deux sièges humains, aucun compagnon IA, vote désactivé. Le brief normal de l'hôte demande une communauté, une ressource commune, des intérêts différents, des décisions libres et des engagements différés. Monde/fondations procédurales explicites ; plan, distribution et ouverture ont reçu de nouvelles réponses OpenAI. Le premier plan et la première ouverture rejetée sont conservés. La réouverture n'a réexécuté que l'ouverture : cinq checkpoints réussis sont restés identiques.

Partie de recette `349d9b15-ff5b-4bcc-8d88-f69cd3ea5b33`, espace isolé `dce07b56-c6ca-44a2-b06e-0c212d4faef0`. Données, identités, Docker, ports et finances sous `/var/lib/talevyr-lot17/stage/`, configurés avant imports. Aucun test n'utilise les données bêta vivantes. Les archives non expurgées et exports narratifs restent privés. Les premiers essais ne sont pas réécrits après correction.

## Ce qui a été joué

Bram Drake, guerrier, est piloté par Alice ; Soren Voss, roublard, par Bob. Leurs biographies confirmées restent conservées. **Les pilotes sont des agents Codex**, limités chacun à sa projection autorisée ; le critique dispose des captures complètes. Son journal externe n'est jamais injecté dans le moteur et ne fournit pas secrètement les actions aux pilotes. Les pilotes utilisent cependant des modèles apparentés et ont souvent choisi la même prudence : ce n'est pas un essai avec deux humains indépendants.

| Épisode | Passages observés | Décisions et conséquences |
|---|---|---|
| A — entrée | Repas, marques d'eau, Aster Quill et Marshal Thorn ; examen de l'appui et du joint | Les PJ proposent une aide limitée et conservent les marques. Un échec fournisseur pendant la réparation est conservé ; une déclaration distincte reprend une tâche plus simple. |
| B — effets et limites | Essai d'un tour d'eau, consultation des jardiniers, dégagement prudent des dépôts | Le récit ultérieur utilise l'appui annoncé stabilisé pour permettre l'essai. L'humidité atteint les premières planches sans retirer les parts des autres. Les PJ refusent un entretien permanent ; un jardinier prend le suivi. Aucun compagnon n'accepte à leur place. |
| C — séparation/reprise | Soren va au jardin bas, Bram reste à Marche du Nord ; lecture de la note d'Aster ; humidité moins régulière vers le verger | Le déplacement canonique rend obsolète la demande d'Alice adressée à Soren. Elle relit sa situation, conserve l'ancien reçu et formule explicitement une autre demande locale à Aster. Après restauration, positions et biographies restent cohérentes. |

Le journal détaillé des contributions, délais d'accusé/résultat, commandes, captures et coûts se trouve dans `qa/artifacts/vps/lot17/critical-record.json`. Avant la bifurcation, 24 contributions textuelles humaines ont été déposées : 22 reçus de boîte, dont une intention ancienne jamais engagée, et deux déclarations natives de déplacement. Les appels IA ne sont pas comptés comme contributions. Pas d'échanges de remplissage après la fin de l'aide de Bram.

Les limites de l'engagement reviennent dans les dialogues et la note d'Aster. **La réparation du banc et l'accord d'entretien ne possèdent pas ici un état physique/engagement typé complet** : une continuité narrative utile ne prouve pas une conséquence mécanique universellement consommable. L'effet canonique le plus net est le déplacement individuel, qui modifie réellement l'éligibilité de l'intention en attente. Aucun objectif fermé ou bonus fictif n'est revendiqué. Un jet de recherche a ensuite été explicitement accepté et déclenché au navigateur pendant la bifurcation : débrut9, total9 contre12, échec ; aucun jet lancé automatiquement.

## Reprises et comparaison des choix

1. Sauvegarde `e6635351-eb10-5cfd-a8bc-f4d40f59cdb6`, redémarrage effectif portail/transport/consommateur/Docker le **17 novembre 2026 à 11:11:20 UTC**. Les PID changent, les joueurs relisent leur partie avant de poursuivre.
2. Sauvegarde `70986da6-0040-5cf9-aa8e-f87aea32af7c`, second redémarrage effectif le **17 novembre à 11:45:20 UTC**, puis restauration par l'API normale. Première réponse503 durant le démarrage du moteur : conservée. La réconciliation explicite réutilise l'identifiant et l'enveloppe de la même opération ; pas de renvoi aveugle d'une action. Nouvelle branche jouable `88cb7c13-0783-4a2e-b224-fa507f4417f3`, anciens checkpoints/branches conservés, aucun coût créé par la restauration.

Les pilotes C reprennent depuis leurs vues seulement : ils retrouvent leurs positions distinctes, les travaux précédents et le refus d'engagement permanent. La source de rappel constatée demeure surtout l'historique récent et ses répétitions. **Cette courte partie en trois périodes ne démontre ni plusieurs jours de jeu ni une récupération au-delà de la fenêtre récente.** Aucun historique artificiellement gonflé n'est présenté comme une campagne longue.

Bifurcation définie avant exécution : `choice-contract.json`, depuis le checkpoint `77ee49b1-c536-598f-8014-35c136ee7223`. Deux intentions proposées par le pilote Bob : retourner transmettre son constat et terminer son aide, ou rester examiner les sillons sans modifier la terre. Les résultats et limites exacts sont consignés dans `choice-result.json`. A reste sans déplacement après destination imprécise, puis reçoit un jet technique sans obstacle décrit que le pilote refuse. B reçoit un jet de recherche adapté, explicitement lancé, qui échoue. Les positions restent identiques : **pas de preuve de deux accès ou engagements durables distincts** ; la comparaison expose encore une rupture de classification. Même partie, dépenses cumulées, aucune délégation copiée. Une différence de prose ne vaut pas à elle seule différence mécanique.

## Ruptures, causes et corrections

| Défaut reproduit | Cause établie | Correction et preuve |
|---|---|---|
| Brief de table rejeté/omis | Le portail ne raccordait pas `prepNotes` au contrat de création/préparation | Champ borné, conservé et transmis aux trois prompts de préparation ; empreinte de dépendances. Avant/après `preparation-*.json`, nouvelle préparation réelle. |
| Ouverture incohérente avec le cadre accepté | Le moteur avait déjà remplacé scène/positions par un libellé proposé avant validation ; le fournisseur copiait cette instruction | Le plan ne déplace plus le canon. Ouverture reçoit identité/référence acceptée ; réparation pré-jeu strictement bornée à la provenance attestée. `opening-reference-*.json`, réouverture réelle, cinq checkpoints conservés. |
| Ancienne intrigue de fuite en anglais dans les fiches privées et le contexte MJ | Dérivés de scénario provisoire, puis caches de résumé/prompts compilés non rafraîchis au plan accepté | Marquage/hachage des seuls dérivés serveur, retrait des privés inchangés non confirmés, réassemblage des segments attestés. BIO, écritures personnalisées et campagnes jouées protégées. Archives séparées des prompts. G1 réel révèle encore le cache compilé, puis correctif `d70dc4c` vérifié par assemblage natif et tests. **La vérification réelle supplémentaire G2 a été bloquée par le contrôle de sécurité de l'environnement ; aucun contournement ni nouvel appel G2.** |
| Panne technique racontée comme pression fictionnelle | Repli ancien ajoutait danger/demande de décision et pouvait consommer une action libre ; rollback perdait sa propre raison par alias | Avis neutre, pas de fiction ou temps ajouté par l'attente ; texte/reçu et résultats établis conservés. Diagnostics copiés avant rollback. Replays et invariants de jets/effets validés, `technical-fallback-*` et `fault-observability-*`. |
| Intention devenue obsolète sans suite claire | Reçu `needs_confirmation` sans parcours contextuel de nouvelle décision | Relire sa projection, conserver texte/reçu initial, adapter ou annuler ; un seul successeur atomique, aucun renvoi d'issue engagée/incertaine. Exercice au navigateur après départ de Soren. |
| « Je me déplace… » non reconnu malgré destination claire | Lacune lexicale ciblée, pas défaut du validateur d'arrivée | Formes déclaratives reconnues ; négation, futur, citation et question restent distingués. Mouvement réel après correction ; validateur inchangé. La première déclaration sans preuve d'arrivée ne déplace légitimement personne. |
| Régie interrompant le moteur | Lecture de toute l'archive et copies répétées de captures sous768MiB ; OOM constaté sur le conteneur de recette | Index léger et détail d'un instant avant décodage ; déduplication des captures. Exports ciblés, « capturé non inclus » distinct de « non capturé ». Aucun plafond RAM relevé, aucune archive effacée. Preuves synthétiques et archive réelle séparées. |

La première attribution « pas de tentative financière » pendant l'échec de réparation était fausse : lecture trop précoce du registre. La tentative réelle existe et sa réservation était conservée. Réfutation explicite dans `repair-refusal-confirmed.json` et `repair-transport-replay.json` ; aucun défaut financier inventé pour justifier un correctif.

## Grille critique, sans moyenne

| Dimension | Verdict | Justification située |
|---|---|---|
| A — situation/scénario | Jouable | Banc, eau, parts et entretien donnent un enjeu compréhensible, des intérêts concurrents et plusieurs interventions plausibles ; sortie de préparation initialement bloquée puis corrigée. |
| B — narration/dialogue | Dégradé | Français sobre et réponses généralement situées ; voix des PNJ peu distinctes, pronom d'Aster fluctuant, rappels répétés, repli initial fautif. |
| C — décision des PJ | Jouable | Aide ponctuelle/refus d'entretien, préservation des marques, départ individuel ; aucun accord collectif imposé. Les choix sont souvent similaires, biais de pilotage explicite. |
| D — canon/règles | Dégradé | Déplacement et garde d'arrivée effectifs, aucun déplacement inventé après refus. Travaux et responsabilités surtout narratifs : portée mécanique non prouvée. |
| E — connaissances | Dégradé | Pilotes limités à leur projection ; pas de lecture critique injectée. Anciens privés provisoires incohérents conservés dans l'essai original ; futures préparations corrigées sous preuve déterministe après G1 réel partiel. |
| F — mémoire/continuité | Jouable dans ce parcours court | Deux disparitions de processus et restauration normale, positions et BIO retrouvées, limites d'engagement rappelées. Rappel lointain hors fenêtre récente non observé. |
| G — interface | Dégradé | Deux comptes, dépôt et suivi, adaptation explicite, bureau/mobile sans débordement. Liste de reçus encombrante et refus de destination encore trop générique pour le joueur. Régie désormais bornée par instant. |
| H — coût/attente | Jouable avec limite Flex | Accusé durable rapide distinct du résultat. Deux429 Flex, usages inconnus réservés. Comparaison ponctuelle du même contexte en Standard réussie, pas benchmark. Mode choisi explicitement, aucun secours financier silencieux. |

## Modèle, coûts, traces et accès

Le catalogue officiel consulté n'a pas fourni de `gpt-6-nano`. `gpt-5-nano` n'est pas introduit comme dépendance : Luna Flex, autorisé et déjà transporté, était moins cher sur l'entrée/sortie utilisées. Après deux429 réels, une comparaison du **même contexte figé** change uniquement le mode Luna Flex→Standard ; résultat alternatif non appliqué. Puis sélection Standard explicite pour la recette, dans le même plafond commun1USD. Ce résultat ponctuel ne garantit pas une latence générale.

Sources officielles datées au contrat : modèles/pricing/Flex dans `LOT17_QUALIFICATION_CONTRACT.md`. Au total27 contributions textuelles (25reçus dont une intention ancienne jamais engagée, plus2déclarations natives de déplacement), et1geste explicite de jet. **32tentatives réelles, 0,020317665USD estimés connus et0,01882775USD réservés pour2usages inconnus**, plus4tentatives de préparation explicitement simulées à coût nul. Total prudent0,039145415USD sous1USD. Les deux délégations principales sont révoquées, le transport de recette arrêté ; les réservations restent conservées. Coûts estimés, pas facture. Comptabilité et tentatives réelles/simulées distinctes : `critical-record.json` ; ACK et file Chiasme : `telemetry.json` :34envois connus/simulés,34ACK durables ; les2usages inconnus restent locaux, jamais exportés comme zéro. Deux réservations inconnues restent prudentes. Les quatre replays de préparation G1 sont explicitement simulés, coût nul, et ne sont pas une seconde campagne réellement conçue par fournisseur. L'appel MJ G1 réel échoué à la vérification de contexte coûte0,00159325USD ; pas de G2 après le refus du contrôle de sécurité.

Régie privée de recette : instance isolée loopback18138, HTTPS local18438. Pour consultation protégée, tunnel `ssh -L 18438:127.0.0.1:18438 root@intelmusic.tech`, puis `https://localhost:18438` (certificat local de recette). Les comptes et mots de passe **synthétiques uniquement** sont dans `/var/lib/talevyr-lot17/stage/control/qa-accounts.json`, mode600, à récupérer par accès VPS autorisé ; aucun secret dans cette page. Ce fichier n'est pas l'activation personnelle de Quentin. La régie est accessible seulement au superadministrateur synthétique ou MJ habilité, jamais par le seul financement/organisation. Exports protégés dans `stage/control/exports/`. Captures d'instants ciblées avec index, pas export intégral prétendu. Consultation/annotation n'altère pas la fiction et ne génère rien.

## Reproduire et vérifier

```sh
# Fournisseurs simulés et bases propres par groupe avant imports :
/opt/talevyr-beta-env/bin/python qa/lot17_regressions.py
# Recette réelle existante : lecture seulement, ne pas recréer les coûts :
/opt/talevyr-beta-env/bin/python qa/lot17_recipe.py costs
/opt/talevyr-beta-env/bin/python qa/lot17_critical_record.py
node qa/lot17_browser.cjs after_restore_confirmed
# Exports autorisés ciblés, aucune inférence :
/opt/talevyr-beta-env/bin/python qa/lot17_exports.py
```

La création réelle est documentée par `qa/lot17_stage_setup.py`, `lot17_recipe.py`, `lot17_pair.py` et le navigateur. Les commandes `prepare/text/roll` peuvent coûter ; elles ne sont pas des commandes de simple consultation et ne sont pas relancées pour reconstruire une preuve. Les scripts d'exploitation de staging ne touchent que leur racine propre.

Régressions sur le candidat commun :156 tests des chemins17/16/13.1/14/15/régie, A2, B5, recette D dans trois processus, JS F/table/contributions/régie. Détails, commandes et empreintes dans `regressions.json`. Les six fixturesv281 restent l'exception de base, non élargie. Un ancien test lobby sans capacité et un ancien testv214 de slot alternatif échouent identiquement avant/après : preuves séparées, assertions métier et garde de budget non affaiblies.

Les observations Chromium sont **effectuées sur le VPS**, deux contextes authentifiés distincts, largeurs1280/390, saisies réelles au début et pour la reformulation ; les autres interventions sont API, pilotées depuis vues autorisées. Elles ne qualifient pas un accès authentifié extérieur, une ergonomie mobile exhaustive ou deux joueurs humains.

## Prochaine priorité unique

Faire passer les **modifications durables du monde et engagements acceptés** du récit aux conséquences canoniques existantes, avec retour clair lorsqu'une proposition n'a pas été appliquée. Le banc réparé et l'entretien limité ont animé cette partie, mais leur portée mécanique reste trop faible. Ce chantier aurait plus d'effet sur la continuité de jeu qu'un changement général de modèle. Pas de nouvelle mémoire, ordonnanceur, benchmark ou campagne supplémentaire dans ce lot.

## Intégration et publication effectives

[PR#22](https://github.com/ThomasValbret/Talevyr/pull/22) fusionnée normalement ; main fonctionnel `fafe6dd542de8c1aac15e740a61035d6351356af`. Application bêta servie **3b1c5530327ee6a9edb458c2ca50347ae14b0f0f**, identique au contenu applicatif fusionné. Portail2909593, transport2909410, consommateur2909595, deux moteurs RPG keyless/networknone image928bff95 ; identités de processus et fichiers/resources concordants.

Sauvegarde fraîche protégée `/var/backups/talevyr/prompt13/sealed-20261117T130959Z-7a49c96a`,37fichiers et copies SQLite restaurées intègres. Aucune restauration de données ; mêmes comptes/droits,11sessions canoniques, BIO/historiques, sauvegardes et registre financier bêta. Fenêtres locales échantillonnées du17novembreUTC :13:09:59.822→13:10:05.370 (sauvegarde≈5,532s), puis13:10:19.860→13:10:25.908 (bascule≈6,044s). Service disponible entre elles. Services historiques235259/628222 préservés. Aucune inférence ou délégation créée par la publication ;32tentatives de recette restent hors bêta.

URL : https://talevyr.intelmusic.tech . Accueil/TLS public et refus anonymes observés depuis le VPS. Outil extérieur inaccessible : aucune qualification authentifiée extérieure revendiquée. Preuves : `publication.json`. Les modifications suivantes purement documentaires ne nécessitent pas de nouveau déploiement.
