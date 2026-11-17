# Inventaire conservatoire et conséquences durables du monde

## Références et limites

Base vérifiée `89c63f59542c683461f067384df73d70c097bcbd`, bêta initiale3b1c553, worktree lié unique `/opt/talevyr-worktrees/world-consequences`, branche `codex/world-consequences-inventory`. Contrat écrit avant raccordements : `WORLD_CONSEQUENCES_CONTRACT.md`. Application finale qualifiée **8252c14fc2602f2cdfad89ab8e7ab624c90b88a1**. Les commits ultérieurs de recettes/preuves/documentation ne modifient pas l'application. La fusion/publication sont attestées séparément par `qa/artifacts/vps/world-consequences/publication.json` lorsqu'il existe.

**Budget0USD.** Aucune clé réelle lue, aucun nouvel appel fournisseur, aucune délégation réelle réactivée. G2 n'est pas réessayée ; la vérification fournisseur supplémentaire du cache17 reste non acquise. Le fournisseur de cette recette est remplacé uniquement à `provider_transport.send_once`, exige un secret `SYNTHETIC-WORLD-`, et son unité interdit INET/DNS (`RestrictAddressFamilies=AF_UNIX`, `IPAddressDeny=any`). Les moteurs restent keyless/networknone. Les réservations et essais17 restent à leur source.

## A — cartographie physique

Le document de référence est [VPS_INVENTORY.md](coordination/VPS_INVENTORY.md), avec son tableau complet à dix colonnes et le manifeste expurgé sous `qa/artifacts/vps/inventory-20261117/`. Départ par `scandir/lstat /opt`,26entrées initiales, puis27avec la racine de worktrees regroupée.97emplacements initiaux expliqués ; les additifs horodatés conservent les créations et changements de cette mission sans remplacer le constat initial.

Constats majeurs :23racines Git réellement liées au dépôt commun, pas autant de clones ;1508changements indexés du dépôt principal dont1501de permissions uniquement,7autres ;689fichiers non suivis dansB à préserver ; anciennes branches non ancêtres dont l'équivalence complète n'est pas supposée ; copie sous `/var/lib/talevyr-lot14` avec11fichiers applicatifs différents de son manifeste annoncé. Les releases sans Git sont comparées par fichiers réels, hors secrets/données, au lieu d'être nommées par leur dossier.

Bêta3b1 et historiquea01 ont des attestations vivantes limitées aux modules indiqués. La recette12 possède une copie6463 exacte sur disque mais **ses modules chargés restent non attestés**. Un ancien serveur8001/PID1269655 utilise `Talevyr-gameplay` et `Talevyr/.venv`, à conserver. Des recettes14 et17 restent actives/consultables. Aucun emplacement n'est déclaré abandonné par absence de processus.

Volume initial `/opt`≈2,28Go alloué, dédupliqué globalement par device/inode ; logique/alloué, dépôt commun, liens durs et couches Docker sont distingués. Ce n'est pas de l'espace récupérable. Les données actives/WAL ne sont pas déclarées identiques par le seul fichier principal. Les contenus ignorés/non suivis et preuves privées restent conservés. **Aucun nettoyage, déplacement, migration, reset/clean/prune/gc ou retrait de worktree.** Les seuls arrêts/redémarrages ultérieurs concernent la recette isolée et la publication bêta explicitement autorisées au voletB.

## B — causes exactes et raccordements

| Chaîne | Trace17 conservée | Premier maillon manquant | Traitement |
|---|---|---|---|
| Appui/joint |5dcc5776 puisf5fe3acb : appui stabilisé, joint restant, puis banc annoncé réparé | Réponses sans bloc `canonical_consequences`, malgré une amorce générique illustrée surtout par un indice. Aucune proposition matérielle n'atteignait le validateur. | Contrat d'émission matériel explicite, contexte de résolution serveur, état partiel séparé, identité et lieu connus, effet consommé par une condition native. Pas de conversion automatique de la prose historique. |
| Aide limitée |fa6d961... : offre d'aide aujourd'hui, acceptation d'Aster | Chemin conversation sans contrat de conséquence, puis consommation du seul texte, ignorant les propositions auxiliaires | Offres personnelles et arbitrage d'engagement par le chemin MJ existant ; propositions validées avant application, parole sans dépense d'action, budgets et auteur préservés. |
| Note d'entretien |986b6c... : travaux terminés ; jardinier propose un suivi | Jardinier non identifié comme acteur stable, et proposition non acceptée | Aucun engagement collectif ni responsable inventé. La recette utilise une offre personnelle explicite et un PNJ déjà identifié. |

Diagnostic exact, requêtes/propositions et versions : `diagnosis-before.json`, `movement-reference.json`. Le parseur de la base89a été rejoué sur copies sans lancer une ancienne application. Les quatre réponses réelles initiales restent sans nouvel effet structuré. La campagne17 n'est pas modifiée.

Défauts supplémentaires reproduits par le raccordement : mise à jour de statut seule refusée trop tôt par la validation de forme ; transition partagée fusionnant des termes privés d'un engagement précédent ; coût élevé autodéclaré confondu avec un sacrifice autorisé ; offre négative et acceptation d'un PNJ explicitement ailleurs. Corrections bornées, échecs avant et preuves après conservés. Ce sont des défauts de validation/orchestration, pas une conclusion générale sur le modèle.

## Contrat effectif

- `location_state` garde identité stable, lieu référencé, condition explicite, transformations et accessibilité. Une proposition partielle ne rétablit pas une fonction complète ; une omission ne transforme plus implicitement l'accès en `true`. L'arbitrage réel d'un jet reste prioritaire. Une décision MJ explicite est nécessaire pour le cas sans jet.
- `commitment` distingueoffered/active/fulfilled/broken. L'offre humaine complète est enregistrée par le serveur dans `offerText`, sans perdre ses limites dans un résumé. Parties, objet, limites et conditions sont immuables après acceptation. Une nouvelle offre a une nouvelle identité.
- Acceptation : auteur humain courant seulement, preuves exactes de son offre volontaire et de l'acceptation attribuée au PNJ ; pas d'autre humain engagé, pas de canal local fictif vers un PNJ dont la position connue diffère. Une acceptation n'est pas un accomplissement.
- Accomplissement/rupture automatique : événement canonique pertinent postérieur à l'acceptation, version de fait correspondante, condition satisfaite et provenance accessible au personnage. Provenances des faits retenus incluses même après éviction de l'index d'événements récents. Les transitions privées restent dans l'API explicitement autorisée ; aucune promotion publique silencieuse d'anciens termes privés.
- Les conséquences relationnelles existantes sont réutilisées. Aucun bonus universel par souvenir/promesse. Une aide reconnue peut ne rien améliorer chez un interlocuteur déjà favorable.
- Proposition matérielle/engagement non confirmé : prose d'accomplissement remplacée par un avis neutre ; proposition, décision et motif restent diagnostiquables. Le code ne prétend pas reconnaître la vérité sémantique de toute prose décorative sans bloc structuré.

`scene.completionRequirements` fournit un consommateur borné des faits existants : familylocation_stateoucommitment,consequenceId,fieldcondition/accessibilité/status,equalsstrict, connaissance facultative `knownByActorId` ou `$actor`. L’opérateur peut les définir par **POST `/api/play/sessions/{sid}/scene/reframe`** avec son autorité existante, huit conditions maximum ; acteur/joueur refusé403, schéma invalide422 sans mutation, omission préserve, `[]` efface explicitement. Aucun choix de condition n'est accordé au joueur, organisateur ou modèle par un nouveau privilège. L'interface de configuration de ces critères et leur génération automatique ne sont pas livrées ; le parcours API native opérateur via le backend protégé est opérationnel. Le proxy joueur du portail exclut `/scene/reframe`, y compris pour une habilitation narrative MJ : aucun nouveau bouton ni privilège portail n'est exposé.

Une condition non établie laisse l'objectif ouvert même horloge pleine, sans supprimer progrès/XP d'action ni inventer la prime de clôture. Les conditions de connaissance utilisent la version connue ; une condition physique sans `knownByActorId` consulte délibérément le monde actuel, sans enseigner un fait à un personnage.

## Deux chaînes qualifiées

La copie isolée part de `contribution-6.json` de17, avant la réparation réussie, avec nouvelles identités techniques, partie et capacités légitimes ; fiction et biographies copiées, aucune autorisation ou dépense historique dupliquée. Ce n'est pas une nouvelle campagne générée.

1. **Matériel :** état initial endommagé explicite → déclaration → réponse17rejouée plus métadonnées **manuellement simulées et signalées** → appui partiel, joint restant/accessibilitéFalse → reprise du joint → étatrepaired/accessibilitéTrue. La proposition est appliquée par parseur, arbitrage et validateur réels, pas par le double. Événement`evt_000022`, identité`divider-repair`.
2. **Engagement :** offre personnelle d'aider aujourd'hui sans modifier les marques ni entretien régulier → acceptation attribuée à Aster →active → refus d'accomplissement prématuré → événement matériel complet → confirmation nouvelle et explicite →fulfilled. Offre complète et limites inchangées, événement`evt_000026`, identité`limited-help`. Le premier refus de statut surb821 garde son reçu ; la nouvelle confirmation après correction utilise une nouvelle commande, jamais une réécriture de ce reçu.

Le double fournit des propositions conformes, sans choisir la réussite selon un numéro de cas. Les réponses17 originales sont conservées séparément. Cela démontre le contrat applicatif, pas que le fournisseur réel émettra toujours ce format.

**Usage ultérieur mécanique par handlers publics :** deux paires d'examens, l'une avec étatpartial/repaired, l'autre avec engagementactive/fulfilled. Même fiche, même intention, mêmes deux dés bruts6et6 ; règles et modificateurs natifs appliqués. Dans les deux paires : progression5/5, état requis absent→objectifactive etXP1 ; état requis présent→objectifresolved etXP3 (action+clôture). Même commande rejouée sans seconde histoire/prime. Les initialisations contrôlées sont distinctes de la chaîne fournisseur ; preuves dans `mechanics/`.

**Autre observation conservée :** après reprise, une négociation normale avec Aster utilise bien la relation issue de l'engagement (`source=commitment_fulfilled`, attitude favorable). Le jet séparé réel de recette échoue ; aucun succès automatique. Le témoin sans cette relation reste favorable aussi : **pas de baisse d'opposition démontrée ici**, saturation légitime. La recetteE, réexécutée, conserve les cas où cette différence compte et le témoin PNJ ignorant. Il n'est pas ajouté de bonus pour fabriquer une différence dans17.

## Reprise, rejeu et rappel

Partie synthétique`5aa0c3cf-7164-4aa2-92d2-299144e0cf34`, espace`383ce74b-5d38-44a0-afcf-c958b45bec9d`. Racine `/var/lib/talevyr-world-consequences/stage/`. Sauvegarde`b082a1f9-4296-5750-8eb0-59fa088c9817`, redémarrage réel du Docker et des services de recette, puis restauration normale sur nouvelle branche`af1d79d1-f3d4-42ec-9578-ab5a841245c0`. Ledger canonique, savoirs, identités/BIO et positions identiques après restauration ; finances non copiées. Rejeu avant reprise : aucun second effet/transport ; ancien chemin de branche après reprise409, sans redirection ni transport.

Sonde hors fenêtre : douze contributions `table_talk` explicitement **synthétiques** déplacent les faits des derniers échanges sans génération ni progrès fictionnel. L'assembleur natif retrouve matériel et engagement dans les conséquences versionnées du personnage. La première sonde composée seulement d'opérations canoniques n'écartait pas l'ancien journal ; son résultatFalse est conservé, et non annoncé comme succès. Ce n'est ni une campagne longue jouée ni une preuve de raisonnement fournisseur.

Le helper de contexte sélectionne au plus quatre conséquences pertinentes depuis le registre existant. Il ne crée pas de mémoire parallèle, ne réinjecte pas un journal du critique et n'utilise pas la valeur privée mondiale à la place de la version connue. Les témoins V1/V2privée/acteur ignorant sont repris des tests15 et d'E.

Retour «au banc» : réponse originaleafcce5...et contexte exact rejoués, destinationproposéeMarcheduNord non établie par le référent de la déclaration/preuve ; rejet conservé, canon inchangé. La réponse joueur demande maintenant de préciser lieu ou repère, au lieu d'un simple avis d'indisponibilité. Un autre cas«atelier» vérifie cette clarification. Aucune règle «banc=déplacement», aucune arrivée non établie acceptée ; résolution automatique d'alias non livrée.

## Régie et navigateur

La sectionSavoirs affiche état matériel et engagements connus, offre d'origine, limites, conditions et états distincts. Pas de nouvel accès narratif lié à l'organisation ou au financement. Deux contextes authentifiés réels,1280/390 : faits après reprise, aucune erreur JS/débordement, organisatrice/financeuse et joueur refusés sur régie/API/exports. Consultation pure, aucun appel d'inférence. Les actions causales sont API, pas présentées comme saisies humaines au navigateur.

Régie administrateur synthétique : deux instants capturés avant/après, branche de reprise, propositions/décisions et états historiques. Quatre instants exportés en HTML/JSON protégés, annotations distinctes de la fiction. Les captures historiques ne sont pas reconstruites depuis la branche actuelle. Exports dans `/var/lib/talevyr-world-consequences/stage/control/exports/`, droits600. Pour consultation privée : `ssh -L 18439:127.0.0.1:18439 root@intelmusic.tech`, puis `https://localhost:18439` (certificat local de recette), connexion synthétique conservée dans le fichier protégé `control/qa-accounts.json`. Ce n'est pas le compte personnel ni l'activation de Quentin.

## Vérifications, coûts et limites

Commandes reproductibles : `qa/world_stage_setup.py`, `world_recipe.py`, `world_causal_recipe.py initial|resume|pressure`, `world_followup_checks.py`, `world_regie_exports.py`, `world_browser.cjs`, `world_regressions.py`. `initial` importe une copie avant première action ; les commandes déjà reçues sont réconciliées par leur identifiant et leur ancien contexte, pas recréées. Ne pas réimporter une fiction jouée. Les fournisseurs sont simulés à la frontière de transport ; règles, autorité, persistance et projections restent réelles.

33tests natifs/contrats sur le dernier raccordement, régressions ciblées14–17/13.1, A2/B5, Dtroisprocessus, Eseptparcoursendeuxprocessus et JSF/table/Savoirs. Détails et empreintes dans `regressions.json`. Première exécution regroupée :210pass+1échec du compteurJSON global de régie ; le test inchangé passe dans son processus propre (5tests),206autres passent séparément. Le runner les isole désormais ; aucun code applicatif ni assertion de régie affaibli. Les sixfixturesv281 restent inchangées, aucun nouvel échec rangé dans cette exception.

Échecs applicatifs et corrections sont séparés des erreurs de harness (libellé de capture, assertions sur snapshot ancien, SHAinitial confondu avec SHAservi, sélecteurs de panneau caché/details). Les sources privées et premiers résultats restent conservés. Aucune qualité générale de scénario, de fournisseur ou de tous les genres n'est revendiquée.

**Dépenses nouvelles0USD.** Tentatives de recette uniquement simulées et identifiées ; coûts/réservations17 inchangés, deux usages inconnus conservés. Les8059000nUSD comptabilisés par les10tentatives SIM sont des valeurs de test, jamais des dépenses réelles. Financement, compteurs, source historique et arrêt final du fournisseur de recette : voir `zero-budget-preservation.json`. La publication ne crée aucune délégation bêta.

Prochaine priorité produit unique : **raccordement des références de lieux connues aux intentions**, avec confirmation contextuelle lorsqu'un alias reste ambigu. Le retour«au banc» reçoit une clarification utile, mais pas encore une résolution de référent suffisamment naturelle. Aucun moteur géographique général ni autre lot lancé ici.
