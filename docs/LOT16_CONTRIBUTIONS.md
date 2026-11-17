# Lot16 — contributions reçues durablement

Base `8d5dcb7f92f28285fbb6e1fa33e6791dc1722a62`, branche `codex/lot16-contributions`. Application finale : **7521297fb703f6d2eb092331cb5a2aad26dd4c0d**. Les parcours Docker et navigateur sont qualifiés sur216a7ac; le seul delta applicatif suivant est la sélection bornée de la liste personnelle, vérifiée par17 tests et une lecture sur la release finale. Bêta vivante au début :c40bf450. Contrat écrit avant l’implémentation : [LOT16_CONTRIBUTIONS_CONTRACT.md](LOT16_CONTRIBUTIONS_CONTRACT.md). Budget réel0USD; aucune délégation historique réactivée et aucun code d’activation personnel utilisé.

## Défaut de départ et raccordement

Reproduction authentifiée sur l’archive exacte de la base : Alice suspendue au RPC, Bob reçoit409 en6,9ms **avant** toute admission persistée. Son texte n’a ni ligne d’opération ni dispatch. Navigation et seconde partie200. Cette première preuve utilise un RPC moteur explicitement simulé; elle qualifie le refus du contrôle-plane avant moteur, pas une résolution native. Les vrais moteurs Docker sont exercés ensuite.

`contributions` dans control.sqlite est une boîte de réception technique, hors fiction et checkpoints. `contribution_views` conserve un contexte minimal issu des projections effectivement lues, pas un second canon. Admission, lecture et annulation n’acquièrent pas le verrou long et ne font aucun RPC ni réservation fournisseur. L’accusé201 suit le commit. Identité client stable, empreinte de la demande et commande native stable; demande identique → même reçu, contenu différent →409. Un accusé volontairement ignoré/rejoué est distingué d’une vraie réponse native perdue après crash.

Le consommateur `beta.contribution_worker` garde le flock de partie existant et les opérations13.1; quatre parties peuvent être examinées simultanément, avec rotation technique pour éviter une famine. Il revalide compte/appartenance/participation/personnage/branche et dépendances (scène, position, cible explicite). Une simple hausse de révision n’invalide pas l’intention. Après compatibilité, l’enveloppe native est enregistrée avec la révision courante; le contrôle optimiste du moteur est conservé. Après engagement, cette enveloppe n’est jamais reconstruite pour réessayer.

Une attente d’initiative, de jet ou de clarification libère le verrou. Les jets et contrôles restent des commandes natives distinctes; aucun jet ou geste humain n’est fabriqué par le consommateur. Recevoir n’est pas appliquer, et l’ordre de réception n’impose pas une priorité fictionnelle universelle.

## Modes, audiences et interface

| Mode | Parcours natif | Audience garantie | Limite |
|---|---|---|---|
| Parole/intention en scène | `/action` avec classes publiques réellement émises par le client | Toute la table; un destinataire nommé ne rend pas le message confidentiel | Arbitrage/règles existants; une demande de jet ou clarification est un résultat traité, pas une réussite physique |
| Question privée sur mes connaissances | `/round/question` | Auteur, plus habilitations narratives MJ/superadministrateur distinctes | Ce que le personnage peut savoir; aucune action mécanique secrète. Entrée incompatible refusée, jamais convertie en message public |

Le partage de la réponse reste `/round/share`, avec destinataires locaux autorisés et version de réponse figée du lot15. Une livraison technique n’invente pas une communication fictionnelle distante. Organisation ou financement seuls n’ouvrent ni les questions d’autrui, ni la régie narrative.

Suivi par auteur : reçue durablement, attente motivée, en cours, traitée/décision, intervention requise, annulée avant traitement, issue incertaine. Texte et identifiant d’envoi sont conservés dans un brouillon contextualisé compte/espace/partie/branche/personnage. Une réponse tardive ne remplace pas un contexte abandonné. Le drapeau serveur d’ancienne branche est respecté même par une page cliente elle-même ancienne. Les résultats historiques n’ouvrent pas automatiquement le récit courant.

Limites de réception :20 contributions ouvertes/auteur/partie,100/partie,2000caractères; saturation429 expliquée, brouillon conservé. Liste personnelle :100 entrées récentes et toutes les contributions encore ouvertes de l’auteur (120maximum). Les détails plus anciens restent disponibles par leur identifiant; aucune contribution ouverte ne disparaît du suivi du fait d’une attente longue. Aucun TTL de contribution ni délai produit universel. Dépôt de secret d’accès accidentel : nettoyage technique avant persistance et envoi, empreinte seule de la demande originale; signalement visible de l’expurgation. La fiction ordinaire n’est pas effacée indistinctement.

## Preuves et résultats

| Cas | Résultat observé | Nature de preuve |
|---|---|---|
| Alice attend, Bob dépose | Docker : Bob accusé≈11ms avant libération d’Alice, navigation≈3ms; seconde partie traitée avant libération. Chromium final : Alice159ms/Bob56ms d’accusé contre3553/3079ms jusqu’au résultat | Vrais comptes, moteur/règles/persistance; seul `send_once` fournisseur simulé avec barrière protégée |
| Accusé ignoré/rejeu | Même contribution, séquence et commande native; texte différent409; pas de deuxième effet | Contrôle-plane réel et recette Docker, réponse initiale volontairement ignorée; DOM simule aussi une perte de réponse réseau |
| Révision avancée par Alice | Bob conserve sa provenance de dépôt puis reçoit l’enveloppe actuelle après comparaison des dépendances; il est traité | Docker; assertions sur les deux révisions, pas de désactivation du moteur |
| Annulation | Course gagnée avant CAS : aucun dispatch; engagement gagné :409 explicite. Annulation réelle depuis le navigateur pendant l’attente | Transactions/autorité réelles, barrières contrôlées; navigateur |
| Panne avant engagement / résultat inconnu | Préparation interrompue peut continuer une fois; dispatch sans reçu achevé reste explicitement incertain, pas de nouvel envoi | Tests ciblés; aucun ancien résultat reconstruit |
| Vrai crash après résultat | Consommateur SIGSTOP pendant attente fournisseur, fournisseur libéré, commande native achevée attestée par lecture SQL; SIGKILL avant accusé contrôle-plane puis redémarrage : même reçu, aucune seconde tentative | Vrais processus Docker/transport/consommateur, fournisseur simulé |
| Redémarrage reçu non exécuté | Arrêt/redémarrage réel portail et consommateur, puis Docker : textes/IDs/états retrouvés; consultation navigateur après reprise sans POST | Deux contextes authentifiés Chromium, données persistantes |
| Question privée | Auteur retrouve question/réponse; pair404, listes/projection/SSE et contexte d’acteur sans contenu privé; partage explicite deV2 malgréV3 ultérieure | Parcours natifs, contrôle-plane, snapshots et flux réels; précision dans les preuves |
| Initiative et jet humain | Combat natif `round_strict` : Bob attend initiative puis jet; Alice déclenche explicitement1d20,18naturel. Le jet répond≈0,59s malgré la tête en attente, Bob devient traitable par l’avancement natif | Initialisation de situation explicitement synthétique; action et jet normaux, aucun résultat forcé |

Transitions réelles finales : Alice dépose une intention adressée à Bob; le déplacement natif validé de Bob vers la cour ne déplace pas Alice, et l’intention ciblée devient `needs_confirmation`. Une sauvegarde/restauration publique produit une nouvelle branche : contribution ancienne conservée/historique, sans nouvel envoi. Bob révoqué pendant l’attente reste403 après restauration; aucun résultat ne lui est livré. Les enveloppes des travaux refusés ne sont pas créées et les tentatives restent inchangées. La régie admin et ses exports JSON/HTML montrent les horodatages de réception/engagement/fin; l’organisatrice reste403. Lectures sans coût ni mutation de fiction. Source des preuves dans [qa/artifacts/vps/lot16](../qa/artifacts/vps/lot16/). La régie autorisée relie ID de contribution, commande, tentative et snapshots natifs. Son panneau de réception est explicitement le journal actuel du contrôle-plane, pas un faux état fictionnel de l’instant sélectionné; enveloppes et capacités ne sont pas exportées.

## Corrections et qualification bornées

- Défaut initial : réception rejetée avant admission sous verrou de résolution; nouvelle réception persistante indépendante.
- Revue de panne : ancien état `dispatching` pouvait rester faussement « en cours » après redémarrage sans reçu; maintenant incertain, aucune réémission.
- UI : le panneau initial sous une section moteur masquée aurait caché les reçus pendant une projection bloquée. Il est sorti de cette section; rechargement réel de Bob sous barrière prouve panneau visible/scène toujours masquée.
- Suivi long : avec101 résultats clos plus récents, la première liste bornée cachait un ancien reçu ouvert. Reproduction contrôle-plane conservée puis requête corrigée : tous les ouverts plus100 récents, sans lecture moteur ni mutation.
- Contrat d’émission : la première validation de prototype refusait `roleplay_utterance` émis par le vrai client. Refus422 reproduit côté contrôle-plane, corrigé en conservant les classes publiques natives, sans accepter une classe arbitraire ou une question privée en mode public. Ce refus n’est pas présenté comme observé au navigateur : les premiers harnais avaient échoué avant cette soumission.

17 tests de contrôle-plane/acceptation/sécurité;4 sondes natives réelles;2 contrôles d’exploitation nouveaux, plus19 existants;25 contrôles ciblés natif/exploitation/transport/régie dans le regroupement conservé (ne pas additionner ces nombres avec leurs recouvrements). UI38 contrôlesJS, dont12 nouveaux et26 F/table. Régressions A2/B5, D trois processus, connaissances15 et reprise native, finance/télémétrie14 :21tests. Commandes/empreintes : [regressions-abdf1415.json](../qa/artifacts/vps/lot16/regressions-abdf1415.json). Les six fixtures v281 restent dans leur exception de base; aucun nouvel échec n’y est ajouté.

Les tests du contrôle-plane remplacent explicitement le RPC pour isoler courses/CAS; ils ne prétendent pas qualifier le moteur. La recette Docker remplace seulement le fournisseur. Les réponses simulées restent identifiées. Chromium est piloté par Codex sur le VPS, deux sessions distinctes,1280/390px, certificat HTTPS interne explicitement accepté; ce ne sont pas deux humains indépendants ni une observation authentifiée extérieure.

Deux erreurs de harnais navigateur (onglet bureau masqué, sélecteur trop large) sont conservées; leurs contributions déjà admises n’ont pas été effacées. Préparation initiale de fixture et permissions/TLS locales corrigées sans modifier de garde applicative ni le proxy public. Les répertoires/identités ont été isolés avant imports, sous le runtime16 ou les répertoires temporaires dédiés de pytest, jamais ceux de la bêta vivante.

## Reprise, financement et exploitation

Le dépôt ne finance rien. Les rôles/modèles/plafonds/délégations sont relus à la frontière14 avant chaque transport; aucun secours implicite. `contribution` est une métadonnée liée à la même tentative autoritaire, sans nouveau registre ni duplication Chiasme. Archives, coûts et réservations historiques restent à leur source.

Après engagement, le consommateur consulte uniquement le reçu natif en lecture seule, avec capacité/personnage/commande liés. Un reçu achevé est projeté depuis son résultat capturé, jamais depuis la fiction courante. Une issue sans reçu achevé reste incertaine. Une révocation interdit la livraison; une branche ancienne n’est pas réattribuée. Une incertitude peut nécessiter la revue13.1 de la partie concernée; aucune réservation n’est effacée pour permettre un essai.

L’unité `talevyr-beta-contributions.service` est incluse dans sauvegarde, maintenance, installation, reprise et préflight d’identité. Stop du consommateur avant moteurs/transport; reprise indépendante des composants; démarrage sous maintenance, aucune nouvelle admission au traitement avant réouverture qualifiée. Voir [RUNBOOK](../deploy/beta/RUNBOOK.md). Une restauration de fiction ne restaure ni la boîte de réception ni les autorisations/financements.

Publication de la seule bêta après qualification finale, fusion normale et sauvegarde fraîche; état effectif à ajouter. Production et recette historiques ne font pas partie de cette bascule. Prochaine priorité proposée : améliorer la confirmation contextualisée d’une intention devenue obsolète, en conservant sa trace et sans la rejouer automatiquement. Pas de canal privé distant, d’ordonnanceur universel ou de résolution parallèle du monde dans ce lot.

## Publication effective — 17 novembre 2026

PR[#20](https://github.com/ThomasValbret/Talevyr/pull/20) fusionnée normalement dans main **243015b53a5bcf5ba0a89bb708a2bb0c384987cd**. Aucun delta applicatif/de lancement avec le candidat final **7521297fb703f6d2eb092331cb5a2aad26dd4c0d**, effectivement servi sur **https://talevyr.intelmusic.tech** depuis son archive figée et image `sha256:6557cfbb3643e788208235cf22905b77bdbbfbc698311b47f0dbf72ec31043f1`.

Identités réelles et ressources attestées : portailPID2453195, transportPID2452995, consommateurPID2453197, deux moteurs RPG sur l’image approuvée sans clés/réseau. Cwd, modules et empreintes vérifiés dans les identités de démarrage; fichiers des moteurs immuables comparés à l’archive. Les deux ressources web `table-round.js` et `table-contributions.js` servies par HTTPS correspondent. Préflight strict réussi avant ouverture; premier sondage pas encore prêt puis succès après0,721s, maintenance restée fermée jusqu’au succès. Aucun nouvel échec de lancement ni erreur pertinente de journal dans la fenêtre contrôlée.

Sauvegarde fraîche quiescente `/var/backups/talevyr/prompt13/sealed-20261117T085821Z-0507a2a8` :37fichiers,187273415octets, manifeste SHA256 `f754c3a63862ef844db1af0fc9fe79d95f6cd78023fc085a98bb0e743736a09d`, toutes les copies SQLite restaurées pour intégrité `ok`. Ancien lancement conservé dans `/var/backups/talevyr/prompt13/update-20261117T085931Z-ffbc6f8a`. Aucune restauration de données; la boîte nouvelle est vide en bêta, aucun compte ou exemple synthétique copié.

Disponibilité de la page d’accueil sondée localement toutes200ms, UTC : sauvegarde08:58:22,129→08:58:24,954 (~2,8s), bascule/maintenance08:59:31,570→08:59:37,411 (~5,8s), reprise entre les deux fenêtres. Mesure locale de cette page, pas qualification de l’ensemble du parcours Internet.

Conservation vérifiée : mêmes5comptes,4appartenances,7participations,7sauvegardes et liens de branches; mêmes11sessions/états canoniques/historiques/biographies/révisions. Registres exacts inchangés (prompt11 :15tentatives; recette14 réelle :8; bêta :0), aucune connexion ni délégation créée dans la bêta. **0USD réel et zéro appel fournisseur payant**. Les14tentatives du stage sont exclusivement simulées, completed/simulation=true, sans usage inconnu; toutes ses délégations sont révoquées et Bob reste révoqué.

Production historiquePID235259/a01c4d9 et recette historiquePID628222/6463ad8 inchangées, aucun redémarrage; Caddy public identique. Worktrees, checkout principal sale, releases, sauvegardes et volumes préservés. Seuls les composants de recette16 ont été arrêtés après qualification, avec leurs données conservées.

Publication/preflight/préservation : [publication.json](../qa/artifacts/vps/lot16/publication.json). Vérification reproductible en lecture seule :

```sh
/opt/talevyr-beta-env/bin/python qa/lot16_public_verify.py \
  7521297fb703f6d2eb092331cb5a2aad26dd4c0d \
  /var/lib/talevyr-lot16/NOUVELLE-PREUVE.json
```

La navigation normale du portail ouvre les parties et leur nouveau suivi. Les preuves authentifiées proviennent du stage Docker/Chromium, pas d’un essai humain indépendant ni d’un client extérieur. Le lot est clos dans ce périmètre; aucune nouvelle campagne ni refonte supplémentaire engagée.
