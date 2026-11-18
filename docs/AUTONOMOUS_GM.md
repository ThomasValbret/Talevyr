# Recette réelle du MJ autonome — 18 novembre 2026 UTC

**Verdict : partie examinable, qualification partielle ; continuité du MJ autonome bloquante au rappel éloigné.** Deux défauts locaux corrigés et vérifiés. Cette recette n’établit ni une qualité narrative générale ni une campagne de centaines d’heures.

## Versions et environnement

Base distante vérifiée `d0ed99838bb3b3bce08a8cfbf5bcc894aefc6545`, bêta initiale `491d25f0ed4b4ef6f5a2d8b6bdb6b65d5404a37c`. Branche `codex/autonomous-gm-20261118`, worktree `/opt/talevyr-worktrees/autonomous-gm`. Premier correctif privé PNJ figé `bd0cdc7e43c60eef397973d4f5cda31bd8d91e04`; candidat applicatif final testé `45d605ff4d2b5d29ac189970cf4d305be4876add`, image `sha256:89dc2036cadbb072e9ef578c7b0b62e14501f22bd4af503f3fde14e9a61eacdb`. Code servi en recette depuis l’archive root-owned, pas depuis le worktree ; dépendances inchangées du parent qualifié491d. Mise à jour de la seule recette après sauvegardes SQLite vérifiées, volumes et finances conservés. La publication bêta sera attestée séparément après fusion ; ce rapport ne la présuppose pas.

Données neuves `/var/lib/talevyr-autonomous-gm/stage`, portail loopback18142/HTTPS local18442. Moteur Docker sans clé et réseau `none`, transport natif privé `beta.provider_transport`, aucune doublure fournisseur dans cette partie. Les comptes techniques sont synthétiques ; aucune utilisation du compte ou de l’activation personnels de Quentin, ni des onze sessions existantes. Services historiques8000/8001/recette12 préservés.

## Ce qui a réellement été créé et joué

Le [contrat préalable](AUTONOMOUS_GM_CONTRACT.md) définit brief, appréciations, conservation du premier essai et budget avant les appels. Le formulaire du navigateur crée une nouvelle partie fantasy/français, deux sièges humains, un compagnon IA, ouverture sociale et brief d’enquête de proximité. Le texte exact effectivement saisi reste dans la capture de création ; il n’est pas présenté comme identique mot pour mot à l’exemple du contrat.

La première préparation a reçu de **nouvelles réponses OpenAI** : plan, distribution et ouverture, précédées de la sonde normale. Aucun ancien plan/distribution importé, aucun reframe correcteur, aucune écriture SQL métier, aucune position/condition/solution ajoutée à la main. Les fondations de bibliothèque restent identifiées : « Les terres des serments », Graphwrite Adventure et composants déterministes de lancement. Le monde entier n’est donc pas une invention neuve du fournisseur. Des cadres internes hérités de routes/fronts restent différents du plan frais ; leur cohérence générale n’est pas qualifiée ici.

La proposition retenue est **Le verger des eaux partagées**, au Pont des serments : comptes de journées d’entretien, priorités divergentes et arrosage. Caed Morrow cherche des témoignages étayés ; Mira Morrow privilégie une aide praticable sans promesse collective. Aster insiste sur les comptes, Thorn sur les contraintes de terrain, les jardiniers veulent être consultés. Cette orientation très forte vers l’entretien communal est une limite du premier essai, conservé plutôt que remplacé par une génération plus favorable. Ce n’était pas une intrigue de réparation écrite par le testeur.

Deux agents pilotes Codex séparés n’ont reçu que leur projection de siège, leurs motivations et les contrôles visibles. Ils n’ont lu ni canon global, ni plan secret, ni régie. Le critique disposait des captures complètes sans fournir ses notes au moteur ou aux pilotes. Biais : l’intégrateur conduit les gestes Chromium ; ce ne sont pas deux humains indépendants. Le dernier contrôle de rappel a été demandé comme sonde explicite au pilote, sans lui dicter un fait secret ou les chiffres attendus.

| Période observée | Parcours et moment significatif | Résultat |
|---|---|---|
| A — découverte | Deux demandes reçues concurremment, discussion avec Aster/Thorn, lecture d’une ligne, petit nettoyage limité et consultation des jardiniers | Accusés75ms/53ms pendant le premier traitement ; indice documentaire accepté ; aide matérielle seulement narrative |
| B — après redémarrage | Sauvegarde depuis Chromium, disparition réelle des processus portail/transport/consommateur/moteur, comparaison tournée/registre, jet humain puis recoupement | Registre conservé ; dé9 contre12, échec maintenu ; Bob attend puis choisit Passer ; aucun accord imposé |
| C — après restauration | Reprise normale de sauvegarde sur branche nouvelle, refus personnels d’organisation/tournée, question de rappel | Refus respectés ; finances inchangées par restauration ; rappel final6/4 contradictoire avec le canon2/1 |

**23 dépôts navigateur,20 traités et3 reçus de clarification explicitement reliés à leurs successeurs**. Le nombre est inférieur au repère24–36 contributions significatives : les clarifications ne sont pas comptées comme autant de scènes réussies. Bob a choisi d’arrêter après son refus accepté ; aucun remplissage n’a été ajouté pour atteindre un compteur. La partie n’aboutit pas à une résolution de l’enjeu communal. Les trois périodes ne prétendent pas être trois actes universels du moteur.

## Deux corrections et vérification réelle

1. **Cadres PNJ privés publiés comme fiction.** Après les deux premiers dépôts, une ligne `npc_incarnated_beat` affichait un hook de régie en anglais comme narration partagée. La réponse fournisseur correspondante était pourtant française. Le même contenu privé était accessible via `state.actors.npcs[].npcFrame` et des seeds de front. Premier maillon défectueux : publication/projection du runtime, pas le modèle. Le correctif marque ces quinze sources structurées comme diagnostics MJ, filtre aussi les anciennes lignes partagées à la lecture, ferme le contournement par les cadres d’exposition et retire les structures privées d’acteur. Les originaux restent dans l’historique/régie habilitée ; aucune réécriture des sauvegardes. Quatre reproductions authentifiées échouent sur491d et passent après correction, avec témoin de fiction publique conservée et lecture opérateur légitime conservant les marqueurs privés. Les nouvelles réponses réelles après mise à jour restent affichées sans le cadre interne. Périmètre ciblé, pas audit universel de toutes les sorties.

2. **Question citée effaçant une tentative indépendante.** La reformulation explicite d’Alice (« je veux examiner maintenant… » suivie d’une question citée) restait en clarification. Le test global du caractère `?` dans tout le message écartait aussi la phrase affirmative hors citation. Le filtre retire désormais les seules clauses interrogatives hors citations avant de chercher la tentative. Le texte intégral et les paroles restent conservés. Trois témoins initialement en échec passent, questions seules/futur/citations restent protégés ;57 tests ciblés passent avec les régressions natives et de confidentialité. La **même reformulation** sur45d obtient une nouvelle réponse OpenAI et produit l’indice documentaire via parseur/validation/persistance ordinaires. Les reçus antérieurs restent reliés, sans nouvel envoi aveugle d’une commande engagée.

Les financements, connaissances/régie et réceptions durables affectés ont également leurs régressions ciblées :63 tests contrats/finances/intention,28 connaissances/régie. Ces nombres se recouvrent partiellement ; ils ne sont pas additionnés en total unique. Aucune assertion métier/autorité affaiblie, aucune exception historique reclassée, pas de relance globale des anciennes QA.

## Continuité, décisions et limite dominante restante

L’indice `registre-promis-effectue-exemple` est un document : **deux journées promises et une accomplie**, sans déterminer l’équipe ni une faute. Identité, valeur et événement sont conservés à travers redémarrage/restauration. Le pilote distingue bien un écart d’une accusation. Son recoupement échoue au dé et ne supprime pas l’information précédente.

Le petit nettoyage de Mira reste explicitement partiel, sans arrêt de l’eau ni remise en état totale. Aucun `location_state`, prêt ou engagement correspondant n’est enregistré : sa conséquence mécanique ultérieure n’est pas démontrée. Le crochet annoncé de retour chez Thorn n’est pas présenté comme une possession du PJ. Une offre de vérification est refusée par le validateur comme engagement non confirmé ; le texte joueur le dit, aucune obligation n’est créée. L’absence d’effet ne devient pas une réussite technique dans le bilan.

Checkpoint de comparaison avant les derniers choix ; branche initiale `671d5ea3-1bd4-4ac7-9ad4-7c88af32ca16`, reprise `78cb77f0-a52a-4309-8441-cab23820e4a3`. Poursuivre la consultation et se retirer produisent des réponses distinctes. Les mêmes records de conséquence, positions et compteurs de scène demeurent : **différence durable de possibilités non établie**. Les deux branches et les21 tentatives déjà présentes au moment de restaurer sont conservées sans duplication. Pas de délégation copiée vers une autre partie.

Rappel final : « pouvez-vous me rappeler les nombres… ? », sans réponse donnée dans la question. Le fournisseur affirme **six promises/quatre accomplies**. L’ancien échange est hors des huit lignes récentes du prompt conversationnel. La requête effective de la tentative `17a74ecbd00c40a4a9f7a110bff1451e` ne contient ni l’identité de l’indice ni sa valeur correcte ; la récupération renvoie biographie/lore/règles, les cinq faits temporels sélectionnés portent sur progression/résultats/blessures/conditions récentes. **Premier raccordement manquant : sélection du canon connu pertinent pour cette question.** L’enregistrement et l’affichage des connaissances contiennent toujours2/1 ; la nouvelle prose ne réécrit pas ce canon. La réponse du modèle invente néanmoins une précision et l’énonce comme certitude. Cette observation ne démontre ni que le modèle réussirait avec le bon contexte ni qu’un simple changement de modèle suffirait.

Ce troisième défaut n’a pas reçu une troisième correction hors limite. La recette et les appels sont clos avec diagnostic précis, sans retouche de la fiction pour masquer la contradiction. Voir [preuve de continuité](../qa/artifacts/vps/autonomous-gm/continuity-verdict.json).

## Appréciations

| Dimension | Verdict | Preuve et limite |
|---|---|---|
| Situation/originalité | Dégradé | Enjeu compréhensible, intérêts distincts ; coordination d’entretien dominante, choix de brief peu discriminant, pas de comparaison de genre qualifiée |
| Liberté | Jouable | Les PJ attendent des preuves, limitent leur aide et refusent ; pas d’accord collectif imposé |
| Français/narration | Jouable sur les dialogues, dégradé globalement | Réponses françaises compréhensibles ; diagnostic anglais corrigé ; quelques formulations vagues et Markdown littéral |
| PNJ | Dégradé | Aster/Thorn ont des priorités reconnaissables ; « équipe/heure montrées » restent longtemps non précisées ; horaires réellement inconnus ensuite reconnus |
| Compagnon | Non qualifié | Lyra est normalement configurée et présente, aucune initiative fournisseur de compagnon exercée ; pas d’implémentation nouvelle |
| Règles/résultats | Jouable dans le cas exercé | Jet humain9/DC12, échec conservé ; pression+1 générique et peu expliquée fictionnellement |
| Canon | Dégradé | Indice accepté/persisté, refus d’engagement protecteur ; aide matérielle et alternative non matérialisées |
| Connaissances/confidentialité | Dégradé après correction ciblée | Fuite runtime reproduite/fermée ; scopes joueur/régie contrôlés ; pas audit complet de toutes les mémoires |
| Continuité | Bloquant pour qualification autonome durable | Canon2/1 conservé mais absent du contexte de rappel ; réponse6/4 contradictoire |
| Interface | Dégradé | Bureau/mobile utilisables, aucun débordement mesuré ; clarification bouclante corrigée, attente de réaction comprise avec aide de lecture du contrôle, compréhension autonome imparfaite |
| Coût/délai | Jouable dans cette recette | Coût faible ; latence distinguée de l’attente humaine et de l’accusé, pas une garantie de service |

Le contraste de style limité au seul plan/ouverture n’a pas été exercé : le portail actuel force les trois checkpoints et exige leurs fonctions financées. Le tick progressif natif n’est pas exposé au gestionnaire. Aucun accès opérateur détourné ni préparation entière supplémentaire pour prétendre avoir isolé une variable. Les déplacements restent intra-description du Pont ; aucun nouveau trajet canonique entre lieux ni plusieurs scènes indépendantes qualifiés.

## Navigateur, coûts et moyens de consultation

Création, préparation, ouverture,23 contributions/clarifications, jet explicite, réception concurrente, sauvegarde et restauration ont été réellement saisis/cliqués avec Chromium depuis deux contextes authentifiés distincts. Bureau1280 et mobile390, captures/DOM conservés ; inspection visuelle ciblée des deux formats. Le registre de connaissances affiché contient2/1 chez les deux sièges alors que le récit final affiche6/4. Les comptes, invitations, biographies et consentements financiers sont préparés par API et identifiés comme tels. Un premier sélecteur de test du registre a rencontré plusieurs `summary` imbriqués ; le harnais a été corrigé puis la lecture rejouée, sans modifier l’application. Aucune observation authentifiée extérieure au VPS revendiquée.

Configuration effective : **gpt-6-luna, Flex, effortnone**, transport Chat Completions, sans secours automatique ni retries SDK cachés. Sources officielles relues au lancement : [modèle](https://developers.openai.com/api/docs/models/gpt-6-luna.md), [tarifs](https://developers.openai.com/api/docs/pricing.md), [Flex](https://developers.openai.com/api/docs/guides/flex-processing). Tarifs appliqués datés16novembre, vérifiés18novembre. Aucun alias inventé ; catalogue autorisé inchangé. Préparation et jeu gardent des plafonds de sortie/timeout propres ; ces timeouts ne définissent pas le rythme de la partie.

| Fonction effectivement appelée | Tentatives réelles | Estimation USD |
|---|---:|---:|
| Plan + sonde normale | 2 | 0,000987125 |
| Distribution | 1 | 0,000520625 |
| Ouverture | 1 | 0,000840875 |
| MJ | 16 | 0,009656775 |
| PNJ | 4 | 0,00084525 |
| Total | 24 | **0,01285065** |

Aucune simulation dans ces24 lignes. Aucune facture ni solde fournisseur attestés. Nouvelle réservation inconnue0 ; plafond opérationnel1USD, connexion bornée0,90 et délégation initiale0,60. La part de0,25 prévue pour vérifications n’a pas été épuisée. Accusés concurrents75/53ms ; transport médian5,991s, maximum28,896s ; dépôt→résultat médian9,864s, maximum174,670s incluant la fenêtre de jet/réaction humaine. Préparation séquentielle environ80s avec sonde. Pas d’aggravation due au simple temps technique affirmée dans la recette.

**24 ACK Chiasme durables** par tentative, schéma2/projecttalevyr, métadonnées financières seules. Délégation et connexion temporaires révoquées, consommateur et transport de cette recette arrêtés ; portail/moteur restent consultables. Les deux usages inconnus historiques restent exactement conservés :0,01882775USD réservés, sans rejeuG2. L’issue incertaine synthétique de la préparation ordinaire reste aussi conservée et séparée. [Bilan dérivé du registre autoritaire](../qa/artifacts/vps/autonomous-gm/result.json), [préservation historique](../qa/artifacts/vps/autonomous-gm/history-preservation.json).

Accès privé : tunnel `ssh -N -L 18442:127.0.0.1:18442 root@talevyr.intelmusic.tech`, puis `https://localhost:18442` (certificat local de recette, distinct du TLS public). Les identifiants synthétiques de consultation restent dans `/var/lib/talevyr-autonomous-gm/stage/control/qa-accounts.json`, root0600. Utiliser l’entrée `admin` pour l’audit isolé, Alice pour son siège/financement, Bob pour son siège ; ce n’est pas l’identité personnelle de Quentin. Régie : `/regie?space=d845df9c-51ce-4e73-b4d7-4ff7878c4770&party=81803788-067b-455a-b2b4-4c8e04fda56c`. Choisir branche puis instant capturé. Exports HTML/JSON par les routes protégées, également sous `stage/control/exports/<branche>/`, root0600. L’organisateur financeur et le joueur ordinaires reçoivent403 sur régie/détails/exports ; aucune publication statique des fichiers. Le transport arrêté ne bloque pas les lectures.

Recette reproductible : scripts `qa/autonomous_stage_setup.py`, `autonomous_recipe.py`, `autonomous_browser.cjs`, `autonomous_concurrent.cjs`, `autonomous_play.py`, `autonomous_exports.py`, `autonomous_report.py`. Le setup refuse un stage existant ; aucune commande ne réinitialise les dépenses. Les décisions privées des pilotes et sorties originales sont conservées dans le stage. Une nouvelle exécution réelle exige son propre périmètre et une autorisation financière ; exécuter les tests déterministes n’appelle aucun fournisseur.

## Suite unique

**Rendre la sélection des connaissances canoniques pertinente pour la question de rappel**, en conservant versions/audiences et la provenance de l’instant. Rejouer le cas enregistré et un témoin différent, puis vérifier réellement une réponse sans souffler les chiffres au modèle. Ce besoin vient d’une contradiction observée, pas d’un projet de seconde mémoire ou d’un benchmark général.

## Fusion et publication effectuées

[PR #30](https://github.com/ThomasValbret/Talevyr/pull/30) fusionnée normalement ; main applicatif `66d19fade839436a33e010f8fb4e670071b864e8`. Aucun workflow GitHub, contrôle distant en échec ou protection contournée. Les fichiers applicatifs de ce main correspondent exactement au candidat45d testé ; les commits suivants portent sur les preuves/documentation/QA.

La seule bêta `https://talevyr.intelmusic.tech` sert désormais **45d605ff4d2b5d29ac189970cf4d305be4876add**, release figée et image indiquées plus haut. Sauvegarde fraîche `/var/backups/talevyr/prompt13/sealed-20261118T102443Z-95fd784b` :37 fichiers, restauration SQL vérifiée, intégritésok. Installateur actuel sous maintenance, préflight strict puis réouverture ; aucune restauration de données. PortailPID996173, transport995909, consommateur996176 ; empreintes des modules et cwd figé attestés. Les deux moteurs sont identifiés dans leur processus servant, image en lecture seule, utilisateur10001, aucun réseau/clé fournisseur, passerelle privée exigée. Les trois ressources de table publiques sont comparées par empreinte à la release.

Comptes/droits/parties/sauvegardes/finances et11 sessions existantes inchangés par comparaison avant/après ; PID historiques inchangés pendant la publication,8001 toujours1269655. Finances de la bêta utilisateur inchangées ; les24 appels de cette recette restent dans son instance isolée. Observation du domaine public depuis le VPS avec DNS/TLS réels, accueil200, APIme/régie anonymes401 ; aucune qualification authentifiée extérieure revendiquée.

Interruptions échantillonnées localement à250ms, UTC : sauvegarde10:24:43,974→10:24:57,274 (13,300s), installation10:25:12,262→10:25:18,301 (6,039s). Il s’agit de deux fenêtres mesurées, pas d’un SLA ni d’une durée exacte au milliseconde. Détails : [preuve de publication](../qa/artifacts/vps/autonomous-gm/publication.json). Le repli conserve les données/engagements actuels ; aucune ancienne fiction ou autorisation n’a été restaurée automatiquement. La publication des correctifs ne signifie pas que le rappel autonome contradictoire est réparé.

Dans la régie privée de recette, la dernière contradiction est annotée à l’instant `41d0c16843264961a9a870b68a5c2a27`, branche `78cb77f0-a52a-4309-8441-cab23820e4a3` ; ajouter `&branch=78cb77f0-a52a-4309-8441-cab23820e4a3&step=41d0c16843264961a9a870b68a5c2a27` à l’URL privée ci-dessus. L’annotation reste hors fiction. Exports privés rafraîchis ; ces lectures n’ont créé aucune tentative supplémentaire. Le certificat local de recette est prévu pour deux jours à compter du18novembre, sans effet sur le certificat public de la bêta.

Limite de clôture après fusion des preuves : une dernière lecture publique `/healthz` par le client système `urllib` a reçu **HTTP403**. Sa cause n’est pas établie ; aucun proxy HTTPS d’environnement n’est configuré et aucun détail de réponse n’a été conservé dans cette commande. Ce contrôle n’a pas été réessayé par un autre outil, identité ou chemin. Il ne remplace pas le succès DNS/TLS/public de10:26UTC et ne démontre pas une panne générale. Vérification locale distincte : mêmes SHA/PID du portail996173, services bêta actifs, maintenance levée ; transport/consommateur de recette isolée toujours arrêtés. Aucun routage, proxy, règle d’authentification ou garde n’a été modifié pour contourner ce refus. [Observation finale](../qa/artifacts/vps/autonomous-gm/final-observation.json). Le dernier parcours public/authentifié reste donc une limite, à distinguer de la provenance locale attestée.
