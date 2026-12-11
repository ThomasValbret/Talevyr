# Journal de l'agente — suites de prompts en live (2026-12-10 → 2026-12-11)

Agente omp, modèle `ollama/mimo-v2.6-pro:cloud` (session `2026-12-10T15-39-16-719Z`).
Trace complète brute de la session : `agent-trace/session.jsonl` (449+ records, textes
utilisateur/agente + appels d'outils). Prompts, inférences et corps de réponses : `traces/`.
**Aucune valeur de secrète copiée** : les clés lues depuis `/home/work/.sec/.yek` (groupes
`NimAgentLibrary` / `nimFactory` / `Talevyr` / `Double-Miroir`) n'ont jamais été affichées
ni écrites nulle part — longueur seule visible (57 o Ollama, 164 o OpenAI).

## Périmètre
1. Installation + vérification console + batterie de tests (rapport déjà poussé).
2. Push additif des artefacts `qa/runtime/` (commit `5514d5b`), mise à jour `main` (`c8a7d4a`, PR #93).
3. Suites de prompts `experiments/creative-pilot` : locale (fixtures), puis **7 modèles en live**.

## Délibérations et décisions (les points où j'ai tranché)
- **Jamais de fabrication de qualification.** Réflexe constant : quand une production ne
  contient pas les champs du contrat, je l'acte et j'arrête au lieu de restructurer
  (« Aucune extraction déterministe ne peut fabriquer les champs manquants sans inventer —
  je refuse de fausser la qualification »). Idem pour l'énum `kind` : aucune retouche des
  réponses brutes, le reçu doit porter exactement les octets du fournisseur.
- **Bornage des coûts.** Rééchantillonnages limités (2-4 max), sondes minimales, arrêt
  immédiat sur « rien n'est produit » (règle utilisateur). La runaway de mimo à
  131 072 tokens de pensée pour 0 caractère a déclenché l'arrêt manuel demandé.
- **Sécurité des secrets.** Clés lues par script avec masquage systématique ; structure du
  fichier de secrets révélée uniquement par libellés/longueurs ; contrôle anti-fuite avant
  commit de cette archive.
- **Push sans écrasement.** Fast-forward additif uniquement (`5514d5b` puis ce commit) —
  jamais `--force`, jamais de réécriture ni d'écrasement de fichier distant.
- **Extraction déterministe, jamais du goût.** `dedrasse.py` : JSON brut → bloc de balises →
  sous-chaîne accolades, dans cet ordre, méthode notée dans `*.extraction.txt`, contenu
  original inchangé. Choix de la tentative 3 pour le scénario luna = critère mécanique
  (`refs ⊆ depth`), pas un choix esthétique.
- **Ne pas modifier l'objet sous test.** Le fix de `pilot.py` proposé mais non appliqué :
  corriger les prompts change le protocole qualifié — arbitrage laissé au commanditaire.

## Modifications apportées (hors dépôt, dans `traces/`)
- `live_openai.py` : appels OpenAI (`max_completion_tokens` 8192 — `max_tokens` refusé par
  l'API, message de correction conservé dans la trace), corps complets archivés.
- `live_ollama.py` → `live_ollama_v1_avant_params.py` (conservé) : correctifs successifs —
  `think:false`, `options.num_predict: 8192`, `format:'json'` (ignoré par la passerelle),
  affichage de section, indices `argv` (deux bugs de mon script, corrigés, traces gardées).
- `dedrasse.py` : récupération déterministe des enveloppes markdown/prose.
- `fit_table.py` : fitter de tables (2 fiches + 2 jets) validé sur les règles luna et mimo
  avant usage (contraintes budget/cap/prérequis vérifiées par `pilot.build_sheet`).
- `run_suite.sh` : pilote de suite par modèle (contrôle des champs contractuels par étape,
  2 échantillons max, `gm` non bloquant car non contrôlé par `validate_case`).
- `/tmp/live_call.py` (appels luna) supprimé avant la consigne « garde tout » — son
  fonctionnement est décrit dans `agent-trace/session.jsonl`.

## Findings (préexistant, aucune ligne du dépôt modifiée)
1. **`pilot.py:26` — schéma auto-contradictoire.** Étape 1 : `RULE_SCHEMA` explicite ;
   étapes 2-5 : « Retourne un objet JSON avec tes propositions, leurs références et leurs
   incertitudes », qui contredit la liste de champs du texte d'étape exigée par
   `run_pilot.validate_stage`. 5 modèles sur 7 suivent la consigne de clôture (enveloppes
   `proposals`/`references`/`uncertitudes` retrouvées mot pour mot). Seul `gpt-6-luna`
   tranche pour la liste de champs. **Correctif** : donner à chaque étape son schéma.
2. **Énum `kind` jamais écrite** (`abstraction`/`ressort`) dans la requête `scenario` alors
   que `validate_stage` l'exige : 4/4 refus chez luna (3 températures), + 2 scénarios à
   `refs` hors `depth`. **Correctif** : écrire les valeurs littérales dans la requête.
3. **Runaway de réflexion** (mimo) : 131 072 tokens de pensée, contenu vide,
   `done_reason: length`, 388 s — corrigé par `think:false` + `num_predict`. Signature
   identique sur `ergo` (2/2 contenus vides, 8 192 tokens brûlés, plafonné).
4. **Ollama Cloud ignore `format`** (sorties structurées non supportées, ollama/ollama#12362
   confirmé par recherche) : 100 % des sorties encadrées ` ```json ` → récupération
   déterministe nécessaire. Corollaire : `validate_case` ne contrôle pas `gm` — la dérive
   d'enveloppe du `gm` de luna est passée dans la qualification.

## Matrice de conformité (extraction déterministe, 2 échantillons max/étape)

| Modèle | `rules` (schéma explicite) | `world` (pied contradictoire) | Qualification D100 |
|---|---|---|---|
| `gpt-6-luna` | ✅ | ✅ | ✅ « Les Heures sous la Tamise » (9 100 issues, invariants exacts) |
| `mimo-v2.6-pro` | ✅ | ❌❌ | impossible |
| `gpt-4.1` | ✅ | ❌❌ | impossible |
| `glm-5.3-flash` | ✅ | ❌❌ | impossible |
| `deepseek-v4.1-flash` | ✅ | ❌❌ | impossible |
| `gpt-4o` | ❌ prose Markdown | — | impossible |
| `ergo` | ❌ contenu vide (runaway) | — | impossible |

## Coût cumulé [INFERENCE]
~50 appels facturés sur la session, ~250 K tokens (dont 145 K de la runaway mimo et 16 K
d'ergo = gaspillage) — de l'ordre de quelques centimes à ~0,1-0,3 $ selon les tarifs,
plafond de 3 (€/$) tenu ×10. Catalogue Ollama Cloud observé (27 modèles) et grille
d'identifiants : `traces/live_ollama.py list` (sortie dans la trace de session).

## Index des traces (`traces/`)
- `request-*` : les prompts exacts envoyés (scellés, non modifiés entre tentatives).
- `response-*.json` : contenus bruts ; `*.body.json` : corps HTTP complets (méta + usage) ;
  `*.thinking.txt` : inférences (490 Ko pour la runaway mimo).
- `raw-*.json` + `*.extraction.txt` : extractions déterministes et leur méthode.
- `refus-*` / `refused/` : réponses refusées conservées à part, motifs de refus.
- `run-live/`, `run-mimo/` : reçus chaînés SHA-256 (`run-live` : 3 acceptés identité réelle).
- `case-*.json`, `table-fit-*.json` : cas assemblés et tables calibrées.
