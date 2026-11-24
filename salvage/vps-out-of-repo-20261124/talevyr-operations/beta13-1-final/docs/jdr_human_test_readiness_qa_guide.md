# Guide QA avant test humain — Graphwrite-RPG v297

## Finalité

La v297 vérifie que le premier test humain peut se concentrer sur le jeu plutôt que sur des blocages évidents, des écrans ambigus ou des fuites de régie. Elle couvre quatre corridors :

1. création et génération du jeu ;
2. salle d'attente et préparation ;
3. entrée en jeu et continuité des tours ;
4. table joueur et confidentialité.

Cette QA est scriptée et instrumentée. Elle ne remplace pas l'observation d'un utilisateur réel.

## Exécuter la campagne complète

Depuis la racine du projet :

```bash
bash qa/run_v297_human_test_readiness_qa.sh
```

Variables optionnelles :

```bash
PYTHON_BIN=python3
GRAPHWRITE_V297_QA_PORT=8899
GRAPHWRITE_V297_ARTIFACT_DIR=/tmp/v297-artifacts
GRAPHWRITE_V297_DB=/tmp/v297-browser.db
```

La campagne :

- construit deux fixtures persistées dans une base temporaire ;
- démarre un vrai serveur FastAPI/Uvicorn ;
- exécute les tests v297 ;
- audite la tuyauterie scénario/provider sans réseau ;
- joue douze tours avec deux PJ IA et une panne provider injectée ;
- contrôle six contrats provider ;
- ouvre le setup, la salle d'attente et la table dans Chromium ;
- vérifie desktop et mobile ;
- teste les notes, thèmes et dés ;
- contrôle les projections joueur/publiques ;
- compile Python et valide les JavaScript.

## Auditer uniquement le créateur de jeu

```bash
python qa/jdr_scenario_pipeline_doctor.py
```

Les cinq cas sont :

- Investigation/Horreur + Ollama local ;
- Aventure fantastique + LM Studio ;
- Cyberpunk + Ollama Cloud direct ;
- Investigation steampunk + OpenAI-compatible ;
- Hard science + llama.cpp.

Le doctor contrôle :

- conservation du choix de l'hôte ;
- conservation de la composition de table ;
- sélection du système de règles ;
- conservation du provider, du modèle et de l'endpoint ;
- minimum de richesse du scénario ;
- intégration de tous les PJ ;
- doctrine scénaristique liée aux règles ;
- absence de vérité cachée dans les vues joueur, lobby public et sync public ;
- dépendance `npc_and_cast → scenario_plan` ;
- consommation effective de l'overlay provider par le scénario live.

Aucun appel réseau n'est effectué.

## Vérifier l'absence de blocage de partie

```bash
python qa/jdr_human_test_readiness_probe.py
```

Le probe exécute :

```text
1 humain + 2 PJ IA + MJ IA scripté
→ 12 tours
→ une panne provider injectée
→ reprise
→ sauvegarde/rechargement
→ contrôle de la projection joueur
```

Les sorties importantes sont :

- `allTurnsAdvanced=true` ;
- `clarificationPending=false` ;
- `saveReloadOk=true` ;
- `hiddenTruthInPlayerView=false` ;
- `gmBackstageKeysInPlayerState=[]`.

## Vérifier l'interface dans Chromium

Le wrapper complet est recommandé. Pour une exécution manuelle :

```bash
python qa/create_v297_browser_fixture.py \
  --db /tmp/graphwrite-v297-browser.db \
  --output /tmp/graphwrite-v297-fixture.json

DB_PATH=/tmp/graphwrite-v297-browser.db \
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 \
python -m uvicorn main:app --host 127.0.0.1 --port 8899
```

Dans un second terminal :

```bash
python qa/jdr_human_test_ui_browser_qa.py \
  --base-url http://127.0.0.1:8899 \
  --session-file /tmp/graphwrite-v297-fixture.json \
  --output-dir qa/artifacts/v297 \
  --output-json qa/artifacts/v297/browser_qa.json
```

Le script contrôle notamment :

- largeur et lisibilité du setup ;
- séparation jeu/provider ;
- absence de débordement horizontal mobile ;
- salle d'attente réelle, sans mock de réponse HTTP ;
- diagnostic technique fermé ;
- absence de termes de régie dans la vue visible ;
- table narrative centrale ;
- fiche et inventaire visibles ;
- notes persistantes localement ;
- thèmes modifiables ;
- dés visibles et animés ;
- journal/récupération fermés ;
- suppression des contrôles de join une fois en jeu ;
- absence de backstage dans les API joueur/publiques ;
- absence d'erreur console ou `pageerror`.

## Contrats provider vérifiés

| Provider | Endpoint par défaut | Secret attendu | Statut sans réseau |
|---|---|---|---|
| Ollama local | `http://127.0.0.1:11434` | aucun | configurable |
| Ollama Cloud direct | `https://ollama.com/api` | `OLLAMA_API_KEY` | bloqué proprement si absent |
| LM Studio | `http://127.0.0.1:1234/v1` | facultatif | configurable |
| llama.cpp | `http://127.0.0.1:8080/v1` | facultatif | configurable |
| OpenAI-compatible | endpoint utilisateur | selon endpoint | configurable |
| OpenAI | endpoint natif | `OPENAI_API_KEY` | bloqué proprement si absent |

Le doctor n'imprime jamais les valeurs de secret. `configured_unprobed` signifie que le contrat est complet mais que le serveur n'a pas été contacté.

## Lecture de la salle d'attente

L'écran doit toujours répondre clairement à quatre questions :

1. **Où suis-je ?** — salle d'attente, pas table active ;
2. **Que fait le logiciel ?** — tâche courante rédigée en langage de jeu ;
3. **Que dois-je faire ?** — partager le code, attendre ou effectuer une action explicite ;
4. **Ce qui est déjà prêt sera-t-il perdu ?** — non, chaque étape est sauvegardée.

Les choix validés par l'hôte restent appliqués. Les catégories de vote ne sont visibles que dans un panneau facultatif.

## Doctrine de la table joueur

La surface normale comporte uniquement :

- le récit ;
- la déclaration libre ;
- la fiche et l'inventaire du personnage ;
- l'ordre de jeu sous une forme compacte ;
- les dés ;
- les notes locales ;
- un journal et une récupération repliés.

N'apparaissent pas en surface normale :

- prompt ou plan MJ ;
- vérité cachée ;
- provider/model/runtime ;
- diagnostics de préparation ;
- résolution secrète MJ ;
- régie PNJ ;
- boutons de forçage de workflow.

Les trois ambiances disponibles sont :

- **Nocturne** : feutre vert sombre et bois ;
- **Parchemin** : table claire, papier et cuir ;
- **Orbital** : surface froide et lumineuse adaptée à la science-fiction.

Le choix reste local au navigateur et n'altère pas la partie.

## Interprétation honnête des résultats

Une campagne verte signifie :

- les corridors testés progressent ;
- les données sensibles ciblées n'atteignent pas le joueur ;
- les états d'attente sont lisibles selon les assertions automatisées ;
- les providers ont des contrats cohérents ;
- les surfaces testées se rendent correctement dans Chromium.

Elle ne signifie pas :

- qu'un nouveau joueur comprend tout sans observation ;
- qu'un provider réel répond bien ;
- qu'une partie est amusante ;
- que l'accessibilité WCAG est certifiée ;
- que tous les navigateurs et OS sont validés.

Le test humain doit donc noter les hésitations, erreurs d'interprétation, temps vers la première action, compréhension de l'attente et sentiment d'être réellement à une table.
