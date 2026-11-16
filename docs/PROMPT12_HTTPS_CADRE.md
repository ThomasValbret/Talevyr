# Recette HTTPS et cadre accepté — 16 novembre 2026

## A — Accès disponible

Ouvrir **https://talevyr-recette.intelmusic.tech/regie**, sans tunnel. Connexion propriétaire normale avec le mot de passe existant, à récupérer par SSH/SFTP dans `/var/lib/talevyr-prompt11/admin-password` (root0600); même identité conservée dans la copie servie. Aucun mot de passe ni capacité dans une URL. Coûts historiques : https://talevyr-recette.intelmusic.tech/ai-costs?session=bab22d71-f187-4f4d-bc56-ebeb10547df0 ; code gestionnaire privé dans `/var/lib/talevyr-prompt11/manager-code`. Le partage joueur est actuellement désactivé. Les coûts ne donnent aucun droit sur la régie narrative.

Sélectionner l’exécution `prompt11-20261116` pour les appels OpenAI historiques, `prompt12-simulation-20261116` pour les nouveaux exemples déterministes. Les étapes `simulation:provider` indiquent explicitement « aucun transport ni coût API » et distinguent le rejeu d’une réponse historique. Aucun prompt HTTP historique manquant n’est reconstruit. Les nouveaux exemples sont `reference`, `bibliotheque`, `hybride`, `ouverture-rejetee`.

Le DNS public du sous-domaine existait déjà et renvoie des A/AAAA Cloudflare; aucun enregistrement n’a été modifié. Aucun autre service ne détenait ce vhost. Caddy a obtenu un certificat d’origine Let's Encrypt (16nov2026→14fév2027); son renouvellement est géré automatiquement par Caddy. Le certificat de bord Cloudflare est aussi validé avec le nom public par le client TLS. HTTPS→Caddy→127.0.0.1:18032; backend uniquement loopback, aucun nouveau port public ni changement de pare-feu. Caddy et l’unité de recette sont activés au démarrage.

Qualification : Chromium bureau et client API sur le VPS, utilisant le vrai nom DNS public, sans Host forcé ni --resolve. Connexion, régie, quatre vues, filtres/exports, partage/révocation et SSE vérifiés. L’outil web extérieur a échoué sur /regie et /healthz : **navigateur extérieur au VPS non qualifié**, sans conclure à une panne du site. La validation ACME extérieure a abouti. Les autres vhosts (racine et mmmarcet) répondent toujours200; leur configuration antérieure est conservée.

Les pages de connexion sont publiques, leurs données sont protégées côté serveur. Visiteur/joueur :403 sur traces et exports narratifs. Coûts joueur partagés :200; après révocation :403, données retirées du DOM; substitution de campagne :401. API de clés locale toujours interdite depuis le domaine public; /api/sessions et /exports/regie.json :404. Origines d’écriture étrangères refusées dans le vhost; aucune origine arbitraire ajoutée à CORS. Authentification par en-têtes applicatifs, pas par cookie ajouté pour la publication. Uvicorn garde sa confiance proxy limitée au loopback; Caddy produit les en-têtes de forwarding, le domaine reste le Host de l’application. Les ressources du nom public sont comparées à l’artefact figé. Cache-Control no-store s’applique aussi aux réponses privées. Aucun répertoire privé n’est monté en statique.

## Référence réellement servie et données

Application `6463ad8e1afb9b922c5d90d7f714c90a69eedd7f`, `/opt/talevyr-recipes/6463ad8-prompt12`, service `talevyr-prompt12.service`, loopback18032. Le SHA est vérifié par manifeste des fichiers contre Git lors de l’archivage; le processus servant vérifie les empreintes avant import et écrit son PID/origines dans `instance.json`. Le code est sous ProtectSystem=strict et ne dépend pas d’un worktree en cours d’édition. Environnement et secrets restent hors Git.

Données courantes de recette : `/var/lib/talevyr-prompt11/prompt12-review/`. Sauvegarde protégée : `/var/backups/talevyr/prompt12-recipe-before-update/`, manifeste privé empreinté dans la preuve. SQLite via API backup en ligne, intégrité sur chaque copie; jamais copie isolée du fichier principal actif en WAL. Pas de transaction globale revendiquée entre bases/fichiers : absence de commande et d’inférence actives contrôlée; les deux workspaces historiques et les quinze lignes d’inférence sont comparés à l’identique. Configuration d’administration adjacente à SQLite incluse. Ancien répertoire `/var/lib/talevyr-prompt11/` et ancienne unité conservés; `talevyr-prompt11.service` est arrêté, une seule recette publique active.

Incident conservé : la première copie avait omis `db/_play_admin_auth.json`. Après une première orientation du proxy vers la copie, la connexion a signalé « admin non configuré ». Le proxy a été remis sur l’ancienne recette; l’absence d’initialisation dans la destination a été contrôlée, puis le fichier d’authentification existant a été copié. Aucun bootstrap ni reset. Vérification locale propriétaire/capacité désormais obligatoire avant orientation HTTPS (`qa/prompt12_local_check.py`). Le fichier original et l’administration de production n’ont pas été modifiés. La recette finale conserve la même identité et les capacités historiques.

Le successeur6463ad8 ne change par rapport au backend testé ba6f8e798bc94861c2fe2039b1fe9f63638d3b20 qu’un libellé du prévisualiseur web (les autres deltas sont outils de recette/proxy). Les tests backend et la recette froide ba6f8e7 sont réutilisés par identité de code; huit contrôles JS et le navigateur sont vérifiés au contenu final. L’artefact ba6f8e7 et les fichiers de lancement avant ce changement restent conservés dans `/var/backups/talevyr/prompt12-web-label/`.

## B — Contrat corrigé

Avant : scenarioMode omis devient library dans le modèle HTTP; resolve_selection sans ID renvoie le premier pack. La sélection world ne tenait pas compte de settingGenre; les chemins cast/scenario non référence retombaient aussi sur le premier pack. Le scénario SF était en outre classé generic faute de reconnaître son tag scifi. Le monde mythos fournissait alors Professor/Reporter. Ce n’était pas une classe déduite de la biographie. L’ouverture fournisseur n’avait aucun lien d’identité obligatoire avec le lieu canonique.

Après : défaut bibliothèque toujours disponible mais tracé `default_library`; les champs explicitement fournis sont conservés. Les défauts de composants utilisent genre déclaré/métadonnées et affinité dans les candidats compatibles. Sans candidat approprié, une explication demande un choix explicite, sans repli silencieux. Les mondes procéduraux gardent leur genre déclaré, notamment hard_science. Les hybrides explicites restent possibles et signalés par la compatibilité. Le mode generate conserve aussi un composant explicitement fourni.

`campaignFrame` conserve IDs, provenance, choix de mode/genre, lieux acceptés et défauts de modèles à confirmer. Les trois contextes de préparation reçoivent ces références et les fiches/biographies courantes. Une ouverture nouvelle doit fournir locationRef.id du lieu accepté. Le nom canonique et les alias explicitement déclarés peuvent désigner cette même identité; une autre identité ou un alias inventé est refusé, récupérable et sans mutation de lieu. Ce contrôle structurel ne prétend pas prouver la justesse de toutes les phrases d’un fournisseur.

Un métier explicite absent du catalogue demande un choix plutôt que de revenir silencieusement au défaut. Une fiche importée utilise son identifiant mécanique stable; l’édition de métier conserve exactement la biographie. La confirmation de fiche passe par le ready existant, avec trace du choix mécanique. Aucune règle artisan/éclaireuse→classe par mot-clé.

Les checkpoints existants reçoivent une empreinte de leurs entrées. La DAG existante invalide uniquement les tâches dépendantes modifiées, avant ouverture de la partie. Changer une fiche reprend distribution/mémoire/ouverture, garde monde/règles/plan et ne remet pas à zéro les budgets. L’ancienne ouverture proposée est retirée de la préparation, jamais utilisée avec les nouveaux choix. Les votes légitimes réattachent le cadre; un choix identique ne reconstruit pas les étapes compatibles. Les anciens brouillons sans nouveau contrat restent lisibles et réutilisent leurs résultats validés; aucune migration ni réécriture de l’histoire du prompt11.

## Reproduire sans dépense

```sh
cd /opt/Talevyr-prompt12
DB_PATH=/var/lib/talevyr-prompt12/check.sqlite \
TALEVYR_CREDENTIALS_FILE=/var/lib/talevyr-prompt12/check-credentials.json \
TALEVYR_SERVER_PROFILE=rpg \
/tmp/talevyr-test-venv/bin/python -m pytest tests/test_prompt12_campaign_frame.py -q
python3 qa/prompt12_local_check.py
python3 qa/prompt12_public_check.py
node qa/prompt12_browser.cjs
node --test qa/test_campaign_ui.cjs
```

Exécuter les suites qui importent l’application dans des processus séparés, avec données configurées avant import : db.database garde son chemin au premier import. Un premier regroupement de suites avait violé cette isolation de fixture; son échec est conservé. Les tests de budget continuent à refuser les reprises hors budget, sans remise à zéro.

La recette froide maintenue est `qa/prompt12_recipe.py PRIVATE_ROOT` (nouvelle base synthétique isolée) puis mode `resume`; elle refuse une création sur son contexte existant. Pour la livraison déjà présente, ne pas la recréer : `... qa/prompt12_recipe.py /var/lib/talevyr-prompt11/prompt12-review resume`. Elle remplace uniquement le fournisseur externe; moteur, autorité, contextes, stockage et projection sont réels. Les régressions D/A/B et prompt11 sont attribuées dans `qa/artifacts/vps/prompt12/result.json`. Les exemples ne prétendent pas provenir de nouveaux appels OpenAI.

## Retour de publication

Pour retirer seulement ce vhost, après comparaison de la configuration courante :

```sh
python3 /opt/Talevyr-prompt12/deploy/vps/prompt12_https.py check
python3 /opt/Talevyr-prompt12/deploy/vps/prompt12_https.py remove
```

Le script sauvegarde le fichier, retire seulement son bloc exact, valide avant reload et conserve les autres hôtes. Une modification concurrente du bloc fait échouer le script. Réinstallation : même script `install`, qui refuse un hostname occupé. Aucun DNS n’est à annuler et aucun certificat privé n’est supprimé. Retirer la route rend la recette indisponible depuis Internet, sans effet sur production.

Retour au code ba6f8e7 compatible avec les données actuelles (seul libellé web différent) :

```sh
systemctl stop talevyr-prompt12.service
cp /var/backups/talevyr/prompt12-web-label/instance.env /var/lib/talevyr-prompt11/prompt12-review/instance.env
cp /var/backups/talevyr/prompt12-web-label/source-manifest.json /var/lib/talevyr-prompt11/prompt12-review/source-manifest.json
cp /var/backups/talevyr/prompt12-web-label/talevyr-prompt12.service /etc/systemd/system/talevyr-prompt12.service
systemctl daemon-reload
systemctl start talevyr-prompt12.service
python3 /opt/Talevyr-prompt12/qa/prompt12_local_check.py
```

Aucune base remplacée. Pour revenir à l’ancienne copie prompt11 sur18031, préserver d’abord les données courantes et comparer les écritures ultérieures : elle ne contient pas les quatre nouveaux exemples. Le retour de routage vers l’ancienne recette a effectivement été utilisé lors du défaut de copie admin. Ne pas restaurer automatiquement une ancienne base après consultation ou jeu légitime. Ne toucher à aucun de ces scripts/unités pour basculer la production.

## Coût et limites

Zéro nouvelle tentative réelle, zéro USD supplémentaire; les quinze tentatives et réservations historiques sont identiques, estimation0.007748375USD et réservation0.001670000USD, pas une facture. ACK Chiasme existant conservé, aucune dépense créée par copie, checkpoint ou consultation. Inférences toujours suspendues, automate de l’exemple de revue explicitement arrêté. La production demeure a01c4d9/PID235259, sans redémarrage ni activation fournisseur.

Chromium bureau observé : contrôles de cadre (sans recréer une campagne), fiches et ouverture sur quatre exemples déjà créés par API, régie et coûts. Mobile et navigateur extérieur non qualifiés. La position du PJ de l’exemple reste inconnue lorsqu’aucune position canonique n’existe; elle n’est pas inventée depuis le lieu de scène. Qualité narrative d’une nouvelle génération réelle non mesurée. Suites suivantes seulement : indices canoniques invalid_clue_shape, puis réception durable de contributions et audiences; aucun de ces chantiers n’est lancé ici.

Intégration suivie par [PR #12](https://github.com/ThomasValbret/Talevyr/pull/12). Le commentaire final atteste le main obtenu; la fusion ne remplace aucune release de production.
