# Régie temporelle et coûts IA — recette privée du 16 novembre 2026

La livraison est consultable sur l’instance de recette séparée, sans déploiement en production. Les inférences sont maintenant suspendues; ne pas effacer son registre pour recommencer la recette. Code applicatif qualifié : `bca14dd67ddf005d869450256d38ab94412a982a`, base main `29d9b2599f909d7faf4352788510b579af6c112c`. Voir [rapport critique](../qa/artifacts/vps/prompt11/REPORT.md) et [preuve expurgée](../qa/artifacts/vps/prompt11/result.json).

## Accès privé Quentin

```sh
ssh -N -L 8766:127.0.0.1:18031 root@srv2084640.hstgr.cloud
```

Ouvrir `http://127.0.0.1:8766/regie`. Récupérer par SSH/SFTP le mot de passe de **recette** dans `/var/lib/talevyr-prompt11/admin-password` (root, 0600), puis se connecter normalement. Ce fichier est distinct du mot de passe de production. La page permet campagne/exécution/étape, panneaux lisibles, prompt réellement envoyé, réponse, validation, différences et annotation séparée de la fiction. Les dates sont horodatées UTC et rendues localement avec fuseau. Une information non enregistrée est « non capturé ».

Coûts : `http://127.0.0.1:8766/ai-costs?session=bab22d71-f187-4f4d-bc56-ebeb10547df0`. Utiliser le code gestionnaire privé `/var/lib/talevyr-prompt11/manager-code`. Vue d’ensemble, rôles, API/modèles et journal partagent filtres, devise USD et tentatives. Graphiques filtrants, détails dépliables, journal paginé, exports JSON et CSV sont utilisables. Le réglage « Partager les coûts de cette partie avec les joueurs » est persistant et désactivé actuellement. Le joueur utilise sa capacité normale de table; il ne reçoit jamais la projection narrative opérateur. La révocation refuse les requêtes suivantes et retire les données du DOM à réception du refus. Elle ne peut rappeler un export déjà téléchargé.

Exports privés à récupérer par canal SSH : `/var/lib/talevyr-prompt11/exports/{regie.html,regie.json,costs.json,costs.csv,interventions.json}`. Le HTML de régie fonctionne sans serveur, navigue par étape et contient les états historiques. Il est réservé au propriétaire : l’expurgation retire les accès/infrastructures, pas le canon secret nécessaire au diagnostic. Les captures Chromium sont dans le même répertoire parent (`browser-*.png`, `costs-*.png`). Ne pas publier ce répertoire. Aucune URL d’accès ne contient une capacité. Le chemin public Internet n’est pas qualifié.

## Fonctionnement et limites

`TALEVYR_REGIE_DB` active capture, garde et stockage local; aucune installation existante n’est activée implicitement. Une unique table `attempts` alimente garde, quatre vues et export Chiasme. L’instance fixe `TALEVYR_BUDGET_USD=1`, `TALEVYR_ATTEMPT_LIMIT=80` (des valeurs plus strictes prévalent). Réserver avant chaque transport, compter chaque nouvelle tentative, conserver une réservation sans usage; remplacer la réservation par le coût connu de la même ligne. Pas de retry SDK. L’arrêt après envoi ne prouve pas l’absence de coût.

Les phases persistées dans `config.generationCostPolicy.phases` sont conception, distribution, ouverture, MJ, PNJ, PJ IA et arbitrage. Mise à jour via le handler `PATCH /api/play/sessions/{id}/generation-cost`, capacité opérateur et commande/révision normales. Préparation `staged_provider_v1`, jeu `on_demand_v1`, version 1. Modèle Luna, Flex ou Standard explicite, effort none/low/medium, plafond et timeout appliqués au transport; aucun secours automatique. Les contraintes existantes du moteur peuvent réduire le plafond de sortie. Les méthodes non disponibles sont rejetées. Les préférences locales ne changent pas ces politiques collectives.

Rythme choisi uniquement pour cette recette : attente préparation 1800 s / timeout 180 s; jeu à la demande, attente 900 s / timeout 90 s. Ce ne sont pas des limites universelles. La réception, l’intention, le jet humain et la conséquence sont distincts. Aucun délai ne fabrique une action ni un événement fictionnel. Une réponse annulée, trop tardive ou incompatible est conservée sans application. Horloge simulée 5 h puis 53 h, timeout technique 17 s distinct : transitions vérifiées, aucune inférence continue pendant ces durées. La préparation reste attachée à une requête ou à son accès de reprise existant; pas d’ordonnanceur autonome livré.

La capture utilise les requêtes finales après assemblage, réponses disponibles, états content-addressés et projections effectivement servies. Elle ne prétend pas capturer un raisonnement interne. Les annotations restent dans la base de diagnostic, hors contexte des personnages. Seul le propriétaire administrateur lit les traces; le gestionnaire de campagne peut lire ses coûts sans accès automatique aux traces globales. Les coûts joueurs utilisent une liste de champs non narratifs, jamais un masquage client du canon opérateur.

Les préparations dédiées antérieures à la création sont rattachées une fois. Une copie de sauvegarde conserve sa provenance et n’hérite d’aucune dépense. Les préparations mutualisées restent historiques chez leur source : aucune répartition inventée. Les anciennes campagnes non instrumentées ne reçoivent aucun coût reconstitué. Une collecte commencée avant création ne signifie pas une facture complète; un usage inconnu reste visible. Coût API local nul et calcul/hébergement non évalué sont distincts (fixture explicite seulement).

## Reproduction sans dépense

Depuis `/opt/Talevyr-regie`, les tests utilisent des chemins temporaires avant import et des fournisseurs simulés explicitement. Ne pas utiliser la base active ni lancer l’ancienne recette globale payante.

```sh
DB_PATH=/var/lib/talevyr-prompt11/check-final-game.sqlite \
TALEVYR_CREDENTIALS_FILE=/var/lib/talevyr-prompt11/check-final-credentials.json \
TALEVYR_SERVER_PROFILE=rpg \
/tmp/talevyr-test-venv/bin/python -m pytest tests/test_prompt11_regie.py tests/test_prompt11_costs.py -q
node qa/prompt11_costs_browser.cjs
node qa/prompt11_browser.cjs regie
node qa/prompt11_exports_browser.cjs
python3 qa/prompt11_export.py
```

Le contrôle navigateur de coûts active puis désactive le partage sur la campagne synthétique. Il ne génère aucune inférence. Les scripts utilisent l’outillage Chromium déjà présent, sans installation graphique supplémentaire. `qa/prompt11_telemetry.py` transmet le registre existant par la file schema 2, project_id=talevyr, ACK durable. Rejouer un ACK n’ajoute ni appel ni dépense. Configuration Chiasme protégée `/root/.config/talevyr/chiasme-ai-cost.env`; ne pas imprimer ses valeurs.

`qa/prompt11_recipe.py` conserve contexte/commandes; `init` refuse un contexte existant. Les douze contributions se trouvent dans l’export annoté : ne pas les rejouer pour remplir les graphiques. Un ancien `load-slot` retourne une copie distincte : la continuité prouvée est celle de la campagne active après redémarrage, et la sauvegarde est consultée séparément.

Le service privé est décrit dans `deploy/vps/talevyr-prompt11.service`. Environnement secret hors Git. Après un changement de code **commité**, `python3 qa/prompt11_manifest.py`, puis redémarrer uniquement `talevyr-prompt11.service` et attendre `/healthz`. Le manifeste valide les empreintes des sources avant import; `/var/lib/talevyr-prompt11/instance.json` atteste PID et modules du processus servant. Ne jamais redémarrer `talevyr.service` pour consulter cette livraison. Les sorties sont autorisées uniquement depuis la recette; production reste bloquée.

Intégration suivie dans [PR #11](https://github.com/ThomasValbret/Talevyr/pull/11); le commentaire final atteste le main obtenu. Cette fusion ne sélectionne pas une nouvelle release pour la production.

Mise à jour Prompt12 : accès désormais publié sur https://talevyr-recette.intelmusic.tech/regie, sans tunnel; consulter `docs/PROMPT12_HTTPS_CADRE.md`. L’ancienne unité18031 est conservée mais arrêtée; la recette courante est figée sur18032 avec copie protégée des données et registre historique inchangé. Les anciennes commandes ci-dessus décrivent l’état de livraison Prompt11, pas une invitation à redémarrer son ancienne instance.
