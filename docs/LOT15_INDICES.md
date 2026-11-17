# Lot15 — indices, connaissances et décisions canoniques

## Candidat et périmètre

Base `f638249f6e20642bc7cde1107bbd9bc89078196d`, branche `codex/lot15-indices-connaissances`, PR [#18](https://github.com/ThomasValbret/Talevyr/pull/18). Contenu applicatif qualifié et figé : **c40bf450f7c3197f3b793f8fe943d5d097c8b9b0**. Les commits suivants ne changent que recettes, isolation de leurs chemins, documentation et preuves. Contrat : [LOT15_CONTRACT.md](LOT15_CONTRACT.md). Aucun nouveau financement réel; le socle14 n’est pas réaudité.

## Reproductions et résultats

| Cas / attendu fixé | Avant / cause établie | Après / preuve |
|---|---|---|
| Indice11 : proposition incomplète non appliquée | Réponse exacte de la tentative9c1aca51030f4db3abd82adf208f034a, applicationd929390, contient `data.time/finding` sans `data.label`; vrai parseur puis `invalid_clue_shape`. Amorce générique `data:{}` ne donnait pas le schéma requis. | Rejeu inchangé reste en attente, canon inchangé. Exemple d’émission unique maintenant exécutable par parseur/validateur. Aucun libellé inventé; cela ne prouve pas qu’un fournisseur réel produira toujours le schéma. |
| AliceV1, BobV2 privée | Fuite confirmée : `consequence_summary(actor_id)` filtrait les clés connues puis copiait le record globalV2. Le cadre temporel d’acteur ne fuyait pas; le cadre canonique filtré pouvait simplement perdre V1. | Résumé, libellés, projection et cadres utilisent la valeur effectivement apprise. Avant partage : AliceV1, BobV2. Question de Bob surV2, Bob apprendV3, partage de sa réponse : Alice apprendV2, pasV3; Bob conserveV3. Le fait mondial n’est pas réécrit. |
| Témoignage/document distinct de vérité mondiale | Une citation démontre la provenance textuelle, pas la véracité de son contenu. | Document affirmant une porte ouverte conservé sans modifier le fait mondial secret « fermée ». Genre d’information et source lisibles; une source privée non étayée dans le récit partagé reste en attente. |
| Objectif conditionné par un indice déterminé | Nouveau raccordement d’auteur `completionRequiredClue`, comparable au garde-fou de possessionA. Sans raccordement, le compteur seul clôturait le témoin. Le +1 d’examen historique ne constitue pas à lui seul un défaut. | Même examen et dé brut19/DC12 : sans connaissance, progression5/5 mais objectif actif, XP1; avec connaissance requise, résolu et XP3 (action1+clôture2). Pas de bonus universel. Le récapitulatif ne prétend plus acquérir un indice absent. |
| Déplacement14, contribution3 | Intention classée mouvement. Destination proposée « route de Gué… » non rapprochée littéralement de « route connue vers Gué… » : `Destination absente ou imprécise.` Aucun catalogue consulté. Récit de départ disant « pas encore arrivée ». | Refus historique conservé. Témoin **explicitement modifié manuellement**, destination seule corrigée, révélait l’acceptation d’un départ comme arrivée : maintenant refusé atomiquement. Contribution5 historique confirmant une arrivée toujours acceptée, autres acteurs immobiles. Questions et projets restent sans déplacement. |
| Rejeu / reprise | Aucun nouvel effet ni transport au rejeu attendu; sauvegarde stable/session jouable distincte. | Rejeux acquisition, partage et jet sans double effet/prime/inférence. Reprise native dans un nouveau processus, puis vrai redémarrage Docker et restauration publique dans une nouvelle branche; identités, biographies, indice et versions connues conservés. |
| Autorité / régie | Organisation ou financement n’accordent pas de pouvoir MJ. | Substitution d’acteur403, visiteur401, contrôles intercampagnesB; joueur/organisateur refusés sur régie et exports. Superadministrateur synthétique consulte plusieurs captures et exports; diagnostics séparés de la fiction. |

Le mécanisme utilise `canonicalConsequenceLedger`, `canonicalTimeline`, `actorBeliefRuntime` et les réponses de connaissance existants. Le partage consomme un snapshot de réponse construit côté serveur, pas une valeur envoyée par le navigateur. Une prévalidation acceptée n’est pas présentée comme une conséquence appliquée. Les motifs physiques sont capturés dans la requête de diagnostic avant rollback, sans les réinjecter dans la mémoire fictionnelle.

## Recettes reproductibles et preuves

Toutes les sources applicatives ont été vérifiées; chemins de données/identité fixés avant imports sous `/var/lib/talevyr-lot15`, jamais contre la bêta vivante. Captures complètes et accès synthétiques restent privés sur le VPS; seuls résultats expurgés et empreintes sont versionnés.

```sh
/opt/talevyr-beta-env/bin/python qa/lot15_recipe.py /var/lib/talevyr-lot15/NOUVEAU
/opt/talevyr-beta-env/bin/python qa/lot15_knowledge_api.py /var/lib/talevyr-lot15/NOUVEAU-SAVOIRS
/opt/talevyr-beta-env/bin/python qa/lot15_objective_check.py /var/lib/talevyr-lot15/NOUVEAU-ABSENT --expect-fixed
/opt/talevyr-beta-env/bin/python qa/lot15_objective_check.py /var/lib/talevyr-lot15/NOUVEAU-CONNU --known --expect-fixed
```

Les chemins doivent être neufs. Les commandes des replays historiques protégés sont dans les scripts et [LOT15_MOVEMENT.md](LOT15_MOVEMENT.md). Le runner natif remplace uniquement le fournisseur; dés bruts fixés à19, demande puis déclenchement humain simulé distincts. Son deuxième tirage technique est recensé séparément; le jet d’action est bien1d20, pas deux dés.

- [Preuves](../qa/artifacts/vps/lot15/) : avant/après, réponses exactes hachées, état inchangé des refus, acquisitions, contextes réellement assemblés, snapshots historiques, objectifs et reprise.
- 69 tests Python ciblés : nouveaux contrats/validation, connaissances, mouvement, autorisations de régie14 et expurgation13.1. Complément : 14 tests existants de conséquences/génération; 24 contrôles de mouvement et 9 d’intention réutilisés ciblés.
- Régressions A2/B5, D trois processus distincts, F/table26 contrôles JS : [commandes et empreintes](../qa/artifacts/vps/lot15/regressions-abdf.json). Brouillon, jet en attente et verrou de soumission préservés.
- Six tests v281 échouent avant les mémoires sur leurs anciennes fiches de métiers non confirmées; mêmes six échecs sur la base isolée, deux tests passent. Pas de correction étrangère ni d’assertion réduite. Premier échec d’outillage jsdom conservé puis relance avec l’installation déjà présente, sans nouvelle dépendance.

## Docker et navigateur réellement observés

Archive applicative figée `/opt/talevyr-beta-releases/c40bf450f7c3197f3b793f8fe943d5d097c8b9b0`, image `sha256:4bc383948375a17d22c2d6e729394ae3841d13605b97a3008cef148eeaeb2414`, Python3.14.4/dépendances verrouillées. Portail et transport propres à15; vrais moteurs Docker sans clé ni réseau. Seule la fonction d’envoi fournisseur est simulée, avec connexion et délégations synthétiques explicites. Le wrapper de recette et son empreinte sont distingués de l’application.

Chromium depuis le VPS, sessions normales et vrais handlers, largeurs1280/390 : lecture différenciéeV1/V2, question et partage par leurs boutons, refus de régie/exports pour joueur et organisateur, consultation opérateur à deux instants, vraie fermeture/reprise Docker. Après reprise, déclaration dans le compositeur, demande de jet puis clic humain séparé : dé naturel16/DC12, succès, objectif4→5 résolu par la connaissance; aucun relancement pour forcer le résultat. Le récapitulatif indique honnêtement l’absence d’une nouvelle acquisition. Les captures ciblées montrent le contenu et son attribution; certaines premières capturesV1 montrent surtout le haut du registre, l’assertion DOM réelle atteste le contenu plus bas.

11 tentatives **simulées**, aucune réelle. Premiers échecs conservés : fournisseur-fixture de plan incomplet correctement refusé par le validateur12; requête de restauration avant disponibilité du worker503; limite de connexion429 lors de répétitions du harness. Corrections bornées du fournisseur simulé et de l’attente du harness uniquement. Fenêtre du limiteur avancée dans la seule fixture isolée, sans modification des protections serveur ou des compteurs vivants. Toutes les délégations synthétiques révoquées et transport de recette arrêté en fin de preuve.

Observation navigateur locale via HTTPS interne explicitement accepté; aucune observation authentifiée extérieure revendiquée. Les snapshots/exports existants ne sont pas reconstruits depuis la branche courante. Les pages de régie restent accessibles uniquement via le compte superadministrateur ou l’habilitation MJ de la partie; le simple organisateur n’y accède pas.

## Limites et arrêt

La correspondance de mouvement est textuelle et bornée, pas un arbitre universel de la vérité, des itinéraires ou de la langue. L’objectif doit déclarer sa dépendance structurée; toute phrase d’objectif n’est pas transformée automatiquement en condition. Les budgets de contexte peuvent omettre une connaissance ancienne au profit d’autres faits récents; l’absence de fuite et la sélection correcte de version sont établies, pas un rappel exhaustif de tous les souvenirs. Le partage démontré est local selon les audiences existantes, pas une messagerie distante. Quelques descriptions de bibliothèque restent en anglais dans la situation synthétique; aucune qualification narrative fournisseur nouvelle.

Publication bêta : en attente de fusion normale et de sauvegarde fraîche, résultat effectif à ajouter ci-dessous. Production historique, recette11/12, anciennes branches, données et registres financiers restent préservés. Suite distincte : contributions durables/audiences, seulement après clôture de ce lot; aucune refonte lancée ici.

## Publication effective — 17 novembre 2026

PR#18 fusionnée normalement, main fonctionnel **68b2ab4161f468e6122e4e2ed7ff8bb5088248cb**. Diff applicatif, moteur, ressources et exploitation nul entre ce main et le candidat testéc40bf450. Publication de cette archive qualifiée, sans substitution par un autre main.

**https://talevyr.intelmusic.tech sert c40bf450** : portailPID2249651, transportPID2249466, deux moteurs RPG sur l’image4bc3839. Identités de démarrage, cwd, empreintes des modules, fichiers immuables des moteurs et ressource web `table-round.js` concordent. Préflight strict final réussi. Premier sondage de démarrage pas encore prêt puis prêt après1,097s; maintenance restée fermée entre-temps. Contrôles publics anonymes refusés; aucune action métier jouée sur les campagnes existantes. Observations authentifiées du jeu et de la régie : recette Docker isolée décrite ci-dessus, pas une qualification extérieure du public.

Sauvegarde fraîche quiescente `/var/backups/talevyr/prompt13/sealed-20261117T070935Z-a292ff29`,37fichiers,187273415octets, empreinte de manifeste `222c163b30b808026cc3f20437ad4ef60625dc77484fc664857a6db37457b8a8`. Chaque base restaurée pour intégrité `ok`; composants tous repris, aucune erreur. Lancement précédent conservé dans `/var/backups/talevyr/prompt13/update-20261117T070955Z-d1134437`. Aucun ancien fichier de données restauré. Toute éventuelle reprise d’exploitation conserve les données, droits et engagements courants; pas de restauration automatique d’une sauvegarde antérieure.

Sonde locale de la page d’accueil toutes200ms, UTC : interruption de sauvegarde07:09:36,175→07:09:41,212 (~5,0s), puis bascule07:09:56,451→07:10:02,714 (~6,3s). Ce sont des mesures locales échantillonnées, pas des mesures du navigateur Internet. Réouverture effective, timer/portail/transport actifs. Aucun journal d’erreur pertinent retrouvé dans la fenêtre contrôlée.

Comparaison avant/après : mêmes5comptes,4appartenances,7participations,7sauvegardes et liens de branches; mêmes11sessions, états canoniques, historiques, biographies et révisions. Registres exacts de tentatives inchangés : prompt11 :15, recette14 réelle :8, bêta :0; aucune connexion/délégation financière créée dans la bêta. Coûts/réservations historiques préservés, **zéro appel fournisseur payant**. Aucun code personnel d’activation utilisé.

Production historiquePID235259/a01c4d9 et recette historiquePID628222/6463ad8 inchangées, aucun redémarrage; configuration Caddy identique. Ancien checkout sale, worktrees, releases, sauvegardes et volumes conservés. Seuls les processus de recette15 ont ensuite été arrêtés; leurs données et preuves restent privées et conservées.

Preuve expurgée [publication.json](../qa/artifacts/vps/lot15/publication.json), commande de vérification en lecture seule `qa/lot15_public_verify.py`. DNS public/TLS vérifiés depuis le VPS avec curl ordinaire; outil web extérieur inaccessible, donc aucune observation extérieure revendiquée. Le client urllib par défaut a reçu403 à la frontière publique tandis que curl fonctionnait; aucune ouverture du proxy pour le contourner. Le lot est clos dans son périmètre.
