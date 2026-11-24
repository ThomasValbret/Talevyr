# Graphwrite-RPG v297 — Human-Test Readiness QA

## Nature de la passe

Passe de QA produit et de correction avant premier test humain. Elle n'ajoute aucun nouveau système narratif ou moteur de règles. Elle vérifie et corrige le parcours complet : création de partie, génération du scénario, salle d'attente, providers, table joueur, confidentialité et récupération compréhensible.

## Corrections principales

- Séparation visuelle et conceptuelle de **Choix de jeu** et **IA & génération** sur `/play`.
- Mode Simple recentré sur les choix nécessaires ; options provider/gouvernance avancées repliées.
- Salle d'attente transformée en surface unique, sans ancien runtime affiché dessous.
- Progression de préparation réécrite en termes compréhensibles et sauvegardés.
- Correction du `ReferenceError: setHidden is not defined`, qui pouvait bloquer l'ouverture réelle de la salle d'attente.
- Correction d'une URL de reprise inconnue : `/play?session=<invalide>` reste désormais sur le setup au lieu d'ouvrir une table vide.
- Projection joueur remplacée par une **liste blanche explicite** ; retrait du dossier MJ, vérités cachées, plans, prompts, fronts privés et diagnostics internes.
- Projection publique du lobby et du sync expurgée.
- Existence même d'un jet secret MJ masquée dans la vérité de résolution publique.
- Table joueur restructurée autour du récit, de la déclaration, de la fiche, de l'inventaire, des notes et des dés.
- Journal et récupération placés derrière des panneaux fermés par défaut.
- Contrôles d'accès/lobby retirés de la table lorsque la partie est en cours.
- Trois ambiances de table sélectionnables et persistantes : **Nocturne**, **Parchemin**, **Orbital**.
- Dés animés sur la table et notes locales persistantes dans le navigateur.
- Probe v290 rendu exécutable directement sans imposer `PYTHONPATH`.

## QA livrée

- `qa/run_v297_human_test_readiness_qa.sh`
- `qa/jdr_scenario_pipeline_doctor.py`
- `qa/jdr_human_test_readiness_probe.py`
- `qa/create_v297_browser_fixture.py`
- `qa/jdr_human_test_ui_browser_qa.py`
- `tests/test_v297_human_test_readiness_qa.py`
- six captures Chromium desktop/mobile dans `qa/artifacts/v297/`

## Résultats

- v297 dédié : **15/15**.
- v277 → v297 : **231/231** en processus isolés.
- historique supporté : **102 passed, 1 deselected**.
- scénario/provider : **5 cas**, aucun appel réseau.
- corridor de jeu : **12/12 tours avancés**, une panne provider injectée et récupérée.
- navigateur Chromium : **30/30 contrôles**, six captures.
- providers reconnus : **6 contrats**.
- smoke HTTP réel : 5 tours, scène résolue, sauvegarde réussie.

## Limites explicites

- Aucun jugement de facilité d'usage humaine n'est revendiqué avant le test humain.
- Aucun vrai appel cloud/local n'a été réalisé faute de clés et de serveurs dans l'environnement QA.
- Les captures navigateur sont faites sous Chromium Linux, pas sur Windows/macOS/iOS natifs.
- Les notes joueur sont locales au navigateur ; elles ne sont pas synchronisées entre appareils.
- Les dés utilisent une animation CSS et les résultats du runtime, pas une simulation physique 3D.
