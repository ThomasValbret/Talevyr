# Talevyr — premier lot d’interface joueur

Livré le 31 octobre 2026, sur la base `graphwrite-rpg_v297_human_test_readiness_qa`.

## Utiliser cette version

Cette archive contient le projet complet avec la nouvelle table, accessible sur `/table` et `/player`. Le serveur et les studios gardent leur fonctionnement habituel. Aucun nouveau framework, service externe, police distante ou appel LLM n’est ajouté.

Décompresser dans un nouveau dossier. Pour une installation Python locale :

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-jdr.txt
python main.py
```

Ouvrir `http://127.0.0.1:8000/play` pour préparer une partie, ou le lien `/table?session=…` de votre partie existante. La table se charge sans compilation du client React. Après mise à jour d’une installation existante, recharger complètement la page pour renouveler les fichiers JavaScript et CSS en cache.

Pour intégrer uniquement ce lot dans une copie de la même v297, utiliser `TALEVYR_UI_LOT1.patch`, fourni à la racine. Depuis la racine de la copie d’origine :

```sh
git apply --check /chemin/vers/TALEVYR_UI_LOT1.patch
git apply /chemin/vers/TALEVYR_UI_LOT1.patch
```

Ne pas appliquer ce patch dans le dossier de cette archive : les modifications y sont déjà présentes. Si votre code a changé depuis v297, comparer les fichiers dans Cursor avant intégration. La livraison n’inclut pas les bases de test, leurs accès, ni les dépendances temporaires utilisées pour la vérification.

## Ce qui change

- Identité Talevyr, en-tête compact et scène identifiable.
- Récit central en typographie de lecture, avec zone de déclaration à portée de main.
- Sur ordinateur : outils regroupés dans une colonne à onglets Fiche, Sac, Dés et Journal.
- Sur petit écran : navigation fixe Récit, Fiche, Sac, Dés et Journal ; un seul espace personnel ouvert à la fois.
- Fiche affichant toutes les caractéristiques et compétences disponibles dans la projection actuelle, ressources et états. L’inventaire dispose de son propre espace.
- Accès direct au jet demandé et pastille sur l’onglet Dés. Les dés libres conservent leurs règles existantes.
- Notes privées clairement identifiées comme locales au navigateur. Le journal de partie reste disponible dans le même espace.
- Brouillon de déclaration conservé par session et personnage, restauré après rechargement, supprimé après acceptation. Si le joueur tape la déclaration suivante pendant l’envoi, elle est conservée.
- Raccourci Ctrl/⌘ + Entrée, focus visible, libellés de champs, zones tactiles et prise en compte de la réduction des animations.
- Menu Table replié contenant l’ambiance, l’accès joueur et le salon. L’accès reste récupérable en cours de partie.
- Navigation mobile vers le récit sans ouverture forcée du clavier.
- Actualisations du récit sans retour automatique en bas lorsqu’on relit ; bouton pour rejoindre le dernier message.
- Les trois ambiances restent disponibles : Nocturne, Parchemin et Néon orbital.

## Correctifs fonctionnels associés

Le contrôle dans le navigateur a révélé une erreur préexistante : `scheduleTableRuntimeActivityTick` et `endTableRuntimeActivity` utilisaient `viewData` et `syncData` hors de leur portée. L’indicateur d’attente pouvait ainsi interrompre une déclaration avant la requête. Ces rendus parasites ont été retirés.

Les déclarations et jets demandés disposent maintenant d’un verrou pendant l’envoi. Un rafraîchissement ou un clic rapide ne doit pas soumettre une seconde commande. Les échecs conservent le texte et libèrent le bouton pour une reprise.

La fiche conserve l’ouverture des caractéristiques lors des actualisations. Un jet invalide est signalé près des dés. Un jet appliqué ne porte plus le texte contradictoire « sans effet mécanique ».

## Périmètre des fichiers

| Fichier | Rôle |
| --- | --- |
| `branch_demo_static/table.html` | Structure de la table, navigation et libellés |
| `branch_demo_static/play-assets/table-ui.css` | Nouvelle présentation, limitée à la table joueur |
| `branch_demo_static/play-assets/table-ui.js` | Navigation, brouillons, indicateurs et focus |
| `branch_demo_static/play-assets/table.js` | Raccord aux vues et commandes existantes, correctifs d’interaction |
| `qa/test_table_ui.cjs` | Régressions sur l’attente et les commandes asynchrones |
| `tests/test_v297_human_test_readiness_qa.py` | Adaptation du contrôle de placement des accès au menu replié |

Les règles, les fournisseurs, le routage de modèles, les projections serveur, le stockage des parties et le CSS partagé des studios n’ont pas été modifiés.

## Vérifications

Environnement Python 3.12, API FastAPI réelle, base SQLite jetable et fournisseur à réponses prédéfinies sans réseau.

- Tests v297 : 15 réussites.
- Tests de dés partagés v152 : 3 réussites.
- Régressions JavaScript de ce lot : 6 réussites, couvrant l’attente, les doubles soumissions, le texte saisi pendant un envoi, l’effacement après succès, la conservation après erreur et le verrou du jet demandé.
- Analyse syntaxique des deux fichiers JavaScript : réussie.
- Navigateur Chromium : connexion à une partie de test, brouillon après rechargement, notes après rechargement, déclaration acceptée, demande de jet, lancement et résolution du jet, réponse du MJ, navigation des outils et envoi par Ctrl + Entrée.
- Rendu vérifié en bureau et dans un cadre mobile de 390 × 844 px. Aucun débordement horizontal observé dans ce cadre. Il s’agit d’une vérification responsive en navigateur, pas d’un essai sur téléphone physique.
- Ambiance Parchemin sélectionnée dans le menu ; ambiances Nocturne et Parchemin inspectées visuellement.

Commandes de contrôle :

```sh
node --check branch_demo_static/play-assets/table.js
node --check branch_demo_static/play-assets/table-ui.js
node --test qa/test_table_ui.cjs
python -m pytest -q tests/test_v297_human_test_readiness_qa.py tests/test_v152_shared_frontend_free_dice.py
```

Deux tests historiques de `test_v151_assisted_player_declaration.py` échouent aussi sur la v297 d’origine : une mutation est envoyée sans `X-Command-Id` (428), et une assertion attend un libellé anglais déjà absent. Les deux échecs ont été reproduits séparément sur la version d’origine ; ce lot ne les masque pas. Le troisième test v151 passe.

## Limites et suite

Ce lot concerne la table joueur. Le lancement de campagne, le studio MJ et la refonte des règles restent des travaux distincts. La qualité narrative d’un fournisseur réel n’a pas été évaluée ici ; certains libellés générés par le moteur peuvent encore apparaître en anglais.

Les notes et brouillons sont propres à ce navigateur ; ils ne constituent pas une sauvegarde serveur de la campagne. Les défauts serveur relevés dans l’audit précédent ne sont pas corrigés par ce lot UI.

La prochaine étape utile est un essai de partie sur cette interface, notamment sur un téléphone réel avec clavier ouvert, puis l’amélioration du parcours de création/reprise de campagne.
