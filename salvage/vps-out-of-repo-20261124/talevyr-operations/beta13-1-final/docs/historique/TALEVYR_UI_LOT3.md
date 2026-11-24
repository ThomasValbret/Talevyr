# Talevyr — lot 3 : connexions IA, mémoire et réglages réutilisables

Livraison du 31 octobre 2026. Projet complet basé sur le lot 2 corrigé du même jour ; les deux lots d’interface précédents et le correctif du lanceur Linux sont inclus.

## Démarrer avec OpenAI, sans Ollama

Dans `/play`, choisir **OpenAI**, puis **Ajouter une clé**. Saisir la clé dans la fenêtre et cliquer sur **Enregistrer la clé**. La liste des modèles est alors demandée au fournisseur. Choisir un modèle de langage dans le menu, puis **Tester le MJ**. L’adresse officielle est préconfigurée : aucun nom de variable d’environnement à saisir.

Pour la mémoire, deux choix :

- **Texte seul**, par défaut : sauvegarde et recherche textuelle sans modèle local et sans appel d’embeddings.
- **Activer la mémoire vectorielle** : sélectionner un modèle d’embeddings, puis **Tester la mémoire**. Le fournisseur du MJ est proposé si aucun autre n’a été choisi. Avec le même fournisseur et la même adresse, la connexion du MJ est réutilisée automatiquement. Un autre fournisseur ou une autre clé peuvent être sélectionnés.

Le bouton **Enregistrer les paramètres** est accessible en haut du parcours. Le brouillon automatique conserve aussi les réglages ; ils sont restaurés au prochain chargement de `/play`. Les validations doivent être refaites après une restauration : un réglage sauvegardé ne prouve pas que le fournisseur répond encore. Le tableau **Avant de créer la partie** indique les éléments prêts, à compléter et facultatifs, avec un lien vers chaque bloc.

## Installer dans une installation existante

Arrêter le serveur Talevyr. Extraire l’archive dans un dossier distinct, puis, depuis le nouveau dossier :

```bash
python3 METTRE_A_JOUR_LOT3.py ~/Talevyr-UI-Lot2
```

Le script vérifie les versions des fichiers avant toute modification. Il refuse d’écraser un fichier de code modifié localement et sauvegarde les anciens fichiers dans `talevyr-backups/lot3-…`. Il conserve les bases, les données, l’environnement Python et les clés existantes. Une vérification sans écriture est possible en ajoutant `--check`.

Relancer ensuite depuis l’installation mise à jour, sans `sudo` :

```bash
cd ~/Talevyr-UI-Lot2
bash ./GraphwriteRPGLauncher.sh --browser-manager
```

Ouvrir `/play` sur `http://localhost:8000` ou `http://127.0.0.1:8000`, puis recharger la page. Aucune nouvelle dépendance de production et aucune migration SQL ne sont nécessaires. Une nouvelle installation peut utiliser directement le dossier complet du lot 3 et son installateur habituel.

Le patch `TALEVYR_UI_LOT3.patch` s’applique au lot 2 corrigé du 31 octobre. Le script de mise à jour accepte également l’ancienne version du lanceur du lot 2 et installe son correctif. Ne pas appliquer les patchs des lots 1 ou 2 après celui-ci.

## Changements fonctionnels

| Besoin | Réalisation |
| --- | --- |
| Entrer et conserver une clé depuis le navigateur | Formulaire de clé masquée, enregistrement local, suppression possible. La clé n’est jamais réaffichée. |
| Adresse automatique | OpenAI et Ollama Cloud utilisent leur adresse officielle. Les services locaux et compatibles OpenAI conservent une adresse modifiable dans les réglages avancés. |
| Choisir un modèle | Liste réellement demandée au fournisseur, actualisable, avec regroupement langage/embeddings/autres. Un identifiant manuel reste disponible en avancé. |
| Éviter les champs inutiles | Champs de variables d’environnement et d’adresse officielle masqués ; paramètres mémoire cachés lorsqu’elle est désactivée ; réglages techniques regroupés dans des volets. |
| Partager une clé | Une connexion enregistrée peut servir à plusieurs IA et à la mémoire. Le choix « Même connexion que le MJ, si possible » suit la connexion principale. |
| Plusieurs contributions | Plusieurs clés peuvent être nommées et affectées individuellement. Il n’y a pas encore de collecte distante des contributions, de rotation automatique ni de partage de facturation. |
| Sauver les paramètres | Brouillon automatique, bouton explicite, restauration de la partie, des fiches, des IA spécialisées et des références de clés. |
| Vérifier avant lancement | Tableau de préparation distinguant connexion, réponse du MJ, paramètres, mémoire et spécialisations facultatives. |
| Embeddings réellement utilisés | Appels OpenAI/compatibles et Ollama ; vecteurs persistés dans les métadonnées SQLite existantes ; recherche hybride sémantique et textuelle. |

Le lot réutilise `aiLaunchSlots`, le routage des rôles, les validations fournisseur, les studios et les sauvegardes existantes. Le champ interne `apiKeyEnv` continue d’accepter les variables d’environnement anciennes ; pour les nouvelles clés, il transporte seulement une référence `talevyr-key:…`. Les adaptateurs résolvent cette référence au moment de l’appel, y compris en streaming. Le contrôle de disponibilité des rôles reconnaît les clés enregistrées.

## Conservation des clés

La saisie se fait dans le navigateur ; le secret est conservé sur la machine qui exécute Talevyr, dans `~/.config/talevyr/credentials.json` par défaut, ou sous `XDG_CONFIG_HOME`. Sous Linux le fichier est créé avec les droits `0600`. `TALEVYR_CREDENTIALS_FILE` permet de choisir un autre emplacement. Ce fichier n’est pas chiffré : il est protégé par les permissions du compte système. Il ne doit pas être partagé avec une archive de campagne.

Le navigateur, les réponses API et les données de jeu conservent uniquement des références. Les clés sont liées à leur fournisseur et à leur adresse ; elles ne sont pas transmises aux destinations de redirections HTTP. Les nouvelles routes de réglages exigent un accès local, un hôte localhost, un en-tête spécifique et, lorsqu’elle est présente, une origine identique. La configuration distante des clés n’est pas incluse dans ce lot. Les joueurs rejoignent la table sans recevoir les secrets.

## Mémoire : comportement et limites

Les vecteurs sont mis en cache dans SQLite et réutilisés après redémarrage. Leur empreinte dépend du contenu, du modèle, du fournisseur et de l’adresse. Les collections et le projet sont filtrés avant les appels de recherche. Chaque récupération sémantique fait un appel pour la requête et peut indexer jusqu’à 64 fragments manquants ; le reste conserve sa recherche textuelle. Une ingestion indexe au maximum 64 fragments immédiatement. Cette borne limite le travail d’une requête, sans garantir un budget monétaire.

Les erreurs réseau, de clé, de quota ou de format réactivent la recherche textuelle. Le statut du moteur indique le mode effectivement utilisé. Les anciens plans mémoire conservent leur comportement tant qu’ils ne sont pas recréés avec la nouvelle configuration. Les modèles proposés sont regroupés par heuristique de nom : la liste API ne garantit pas leurs capacités. Un test réel de génération ou d’embeddings reste nécessaire. Les modèles OpenAI de raisonnement utilisent `max_completion_tokens` et omettent `temperature`, mais un modèle spécialisé ou limité à une autre API peut encore refuser le test.

## Vérifications réalisées

93 tests ciblés passent :

- 51 tests Python : 20 nouveaux tests de connexions, confidentialité et mémoire, plus 31 tests de préparation, répartition IA et lanceur.
- 3 nouveaux tests d’intégration : clé enregistrée → validation → création → mémoire sémantique, clé supprimée, refus d’utilisation distante des clés enregistrées.
- 5 tests d’intégration de préparation du lot 2.
- 15 tests de disponibilité v297 ; l’attente de l’adresse OpenAI a été mise à jour pour son adresse désormais explicite.
- 19 tests JavaScript, dont 5 nouveaux essais du DOM complet et des vrais scripts : saisie de clé, découverte des modèles, partage avec les embeddings, restauration, deuxième clé facultative, invalidation d’une réponse de validation devenue obsolète et visibilité conditionnelle.

Ces tests utilisent des clés inventées et des transports simulés. Aucun appel payant ni essai avec une clé utilisateur n’a été fait. Le navigateur connecté n’a pas répondu et l’aperçu local du navigateur de secours était inaccessible ; la validation visuelle réelle sur Chromebook reste à effectuer. Les tests du DOM ne remplacent pas cette vérification.

Les contrôles historiques supplémentaires v79, v250 et v257 passent. Huit échecs supplémentaires ont été reproduits sur le lot 2 de référence dans v215, v216, v243, v244, v255 et v256 : assertions de texte ou de routage anciennes, validations fournisseur omises ou accès à une session sans capacité d’opérateur. Ils ne sont pas corrigés ici. La suite historique complète n’est pas déclarée verte.

Commandes de reproduction (chaque suite d’intégration dans son propre processus, à cause de l’initialisation historique de SQLite à l’import) :

```bash
python3 -m pytest -q tests/test_talevyr_provider_settings.py tests/test_talevyr_launch_workflow.py tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py tests/test_launcher_display_fallback.py tests/test_v272_native_tkinter_launcher_restore.py tests/test_v266_browser_manager_launcher_fallback.py
python3 -m pytest -q tests/test_talevyr_connections_integration.py
python3 -m pytest -q tests/test_talevyr_launch_integration.py
python3 -m pytest -q tests/test_v297_human_test_readiness_qa.py
node --test qa/test_campaign_ui.cjs qa/test_table_ui.cjs
# Dépendance de test uniquement, dans un dossier séparé :
npm install --prefix /tmp/talevyr-ui-tests jsdom@26 --ignore-scripts
NODE_PATH=/tmp/talevyr-ui-tests/node_modules node --test qa/test_provider_settings_ui.cjs
```

Le patch et le script de mise à jour sont vérifiés sur des copies du lot 2 : application, conservation des données témoins, refus d’un code modifié et deuxième exécution sans modification.

## Références des protocoles

- [OpenAI : liste des modèles](https://developers.openai.com/api/reference/resources/models/methods/list).
- [OpenAI : création des embeddings](https://developers.openai.com/api/reference/resources/embeddings/methods/create).
- [OpenAI : paramètres de génération](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create).

Les adresses et protocoles des fournisseurs déjà présents restent définis par les contrats du projet ; aucun tarif ni catalogue de modèles n’est figé dans l’interface.
