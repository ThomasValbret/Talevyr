# Prompt12 — accès publié et contrat de cadre corrigé

A est disponible : **https://talevyr-recette.intelmusic.tech/regie**. Publication initiale de la régie bca14dd dès15:21UTC, indépendamment du travail de correction. B est consultable sur cette même URL, depuis l’artefact figé `6463ad8e1afb9b922c5d90d7f714c90a69eedd7f`; backend qualifié à `ba6f8e798bc94861c2fe2039b1fe9f63638d3b20`. Le seul delta applicatif suivant est un libellé de prévisualisation web. Base main `f54a66ac96e678912096e242c9f320eb746b4a98`, branche `codex/prompt12-cadre-https-2026-11-16`. Aucun déploiement production.

## Accès, limites et retour

DNS A/AAAA public déjà présent derrière Cloudflare, aucune modification DNS. Vhost Caddy dédié, certificat d’origine Let's Encrypt valide et renouvellement automatique, TLS de bord validé par nom. Backend127.0.0.1:18032 uniquement; autres vhosts conservés et sondés200. L’URL est vérifiée depuis le VPS avec DNS public et Chromium réel; outil web extérieur inaccessible sur deux essais, donc consultation authentifiée extérieure non qualifiée. Validation ACME extérieure réussie.

Propriétaire : connexion, régie et exports protégés fonctionnent. Visiteur/joueur :403 aux données narratives et exports. Gestionnaire : quatre vues de coûts; joueur seulement après partage explicite, révocation403 sur vues/détails/exports et nettoyage du DOM. Substitution de campagne401. Clés locales toujours interdites, routes GraphWrite et répertoire privé d’exports404. SSE reçu par nom public. Origines étrangères d’écriture403, aucun élargissement CORS, aucune capacité dans une URL. Ressources publiques comparées à l’artefact; origine des modules attestée par le processus servant et manifeste vérifié contre Git.

L’incident d’omission du fichier d’authentification adjacent à SQLite est conservé dans result.json et expliqué dans le guide. Retour immédiat sur l’ancienne instance, destination encore non initialisée vérifiée, copie du fichier existant, aucun bootstrap ni reset; accès local vérifié avant republication. Le script de snapshot et le préflight ont été corrigés. L’ancienne recette et ses données sont conservées, son service arrêté après validation de la nouvelle; production jamais redémarrée.

## Cause et portée du correctif

Le modèle HTTP injectait library sans tracer son caractère implicite; les sélecteurs sans identifiant prenaient le premier monde et, selon les règles, les premiers cast/scenario. Le genre demandé ne guidait pas ces défauts. Le tag scifi n’était pas reconnu par la compatibilité, donc le scénario SF paraissait generic. Le monde mythos sélectionné produisait Professor/Reporter. Enfin le contrat d’ouverture fournisseur ne liait pas sa réponse à l’identité du lieu canonique.

Correctifs : défauts compatibles et provenance explicite; choix personnalisés/hybrides conservés; identités acceptées transmises dans les trois contextes; référence obligatoire de lieu pour les nouveaux cadres, alias seulement explicitement autorisés; aucune mutation de lieu pour justifier un texte reçu. Métier inconnu soumis à choix au lieu d’un repli silencieux, fiche importée identifiée par son build stable, biographie libre conservée à l’édition. La confirmation native ready trace le choix mécanique. Les empreintes optionnelles des entrées utilisent la DAG/checkpoints existants pour ne reprendre que les dépendances incompatibles. Aucun nouveau système de tâches ni classification mécanique par mots de biographie.

| Recette | Attendu | Observé |
|---|---|---|
| Référence avant | fantasy, composants cohérents | Monde black_lodge_mythos, cast frontier_company, scénario breach_at_burn_scar, lieu Boarding House, Professor/Reporter : défaut reproduit sur main de référence, sans appel |
| Défauts après | Sélection selon genre, défaut traçable | Emberfall fantasy, distribution fantasy, scénario fantasy, métier initial Éclaireur et mode default_library; identités persistées |
| Bibliothèque explicite | Préserver IDs/mode/règles | Emberfall + d20_light + frontier_company + watchtower_relic conservés |
| Hybride volontaire | Pas de normalisation arbitraire | Monde mythos, cast SF, scénario SF, genre déclaré fantasy et Cartographe atypique explicitement choisi conservés, avertissements de compatibilité |
| Ancienne réponse d’ouverture rejouée | Rejeter le lieu non lié | Réponse OpenAI historique sans locationRef rejetée, étape récupérable; aucun déplacement ni nouveau lieu inventé |
| Alias | Identité stable, nom autorisé distinct | Alias explicite validé avec même ID; autre ID ou faux alias rejeté |
| Fiche/biographie | Choix explicite et texte exact | Édition native vers un autre métier, texte confirmé inchangé; import conserve roleId/allocation |
| Dépendance pertinente | Reprendre distribution/mémoire/ouverture seulement | Monde/règles/plan inchangés; sur la référence : plan1, distribution2, ouverture2; demande répétée sans exécution supplémentaire |
| Deux processus | Relire mêmes objets persistants | PID606293 puis606425; choix, fiches, composants et checkpoints égaux; aucun appel fournisseur simulé à la reprise |
| Ancien brouillon | Ne pas régénérer un checkpoint validé sans nouvelle preuve | Format sans campaignFrame/inputFingerprint relu et réutilisé; pas de réécriture historique |

La reproduction de sélection avant reprend genre/mode implicite/seed et nombres de sièges de référence; la recette maintenue réduit ensuite la table à un siège pour borner la preuve des mêmes raccordements. La sélection fautive survient avant la construction des personnages. Les captures du prompt11 restent inchangées; le rejet est un rejeu clairement marqué, pas une nouvelle génération réelle.

## Vérifications attribuées

8 tests de cadre,19 tests prompt11,6 A/B ciblés (68 autres désélectionnés), recette D dans3processus et8 contrôles JS. Origines des modules contrôlées avant recette. Deux échecs intermédiaires conservés : budget simulé initial insuffisant pour une reprise (garde correctement maintenue, budget de fixture déclaré explicitement), puis regroupement de suites ayant importé db.database avant leur changement de chemin. Les suites finales utilisent des processus séparés, chemins configurés avant import. Aucune assertion métier/autorité diminuée.

Chromium bureau sur le nom public : contrôles de choix (sans soumission supplémentaire), fiches et projection des quatre exemples, ouverture réelle affichée à Mosswatch Outpost correspondant à l’objet canonique, régie et quatre onglets de coûts avec filtres/partage-révocation. Les exemples sont créés par handlers API légitimes; la navigation est automatisée, pas une partie indépendante de joueurs humains. La position du PJ reste honnêtement inconnue lorsqu’elle manque au canon; elle n’est pas remplacée par le lieu de scène. Le mobile n’est pas qualifié.

Les deux sessions historiques (campagne et copie de sauvegarde native) restent byte-identiques dans leur workspace. Les15tentatives, IDs, payloads, usages, coûts et réservations sont identiques entre source conservée et copie servie. Aucune tentative réelle supplémentaire, aucun USD supplémentaire, réservation0.001670000USD conservée et sous-total estimé0.007748375USD; pas une facture. ACK Chiasme précédent conservé, pas de nouvel envoi ni remise à zéro. Inférences suspendues et production a01c4d9/PID235259 inchangée.

Guide de connexion, scripts, chemins de sauvegarde et retours précis : [docs/PROMPT12_HTTPS_CADRE.md](../../../../docs/PROMPT12_HTTPS_CADRE.md). Données, secrets, snapshots complets et captures restent protégés sur VPS. Limite : contrôle d’identité/alias et cohérence de contexte ne garantissent pas toutes les phrases d’une future narration réelle. Aucun nouvel appel OpenAI n’était nécessaire pour démontrer ce contrat. Suites suivantes uniquement : indices canoniques invalid_clue_shape et réception durable de contributions/audiences, sans les lancer ici.
