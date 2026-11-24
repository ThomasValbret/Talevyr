# Rapport bref — différences attendues entre les dossiers Talevyr*/talevyr* de /opt

Généré le 2026-11-18 à partir de l'inventaire de 76 sites (69 643 fichiers de
code empreintés), des traces de comparaison (`différenceentrefonction.md`), de
la carte structurelle (`Différence entre dossiers.md`) et du dernier fichier
`.md` (par date) de chaque dossier de haut niveau.

## Ce que sont les dossiers

Toutes les copies dérivent du même dépôt GitHub `ThomasValbret/Talevyr` (JDR
narratif « table vivante » : moteur Python `branch_demo`, portail `/beta`,
régie `/regie`, client web `client/`, recettes `qa/`). Les 27 dossiers de haut
niveau jouent quatre rôles distincts :

- **Copies de travail par lot** (21 dossiers `Talevyr-*`) : un checkout figé
  par lot de développement, base commune du 11 novembre 2026 (`VPS_STATUS.md`
  identique dans release/gameplay/openai/lot-a…lot-j/lot16/regie… = reprise
  VPS du 11 nov.) enrichie par lot : lot14 (financement par partie),
  lot15 (indices/connaissances canoniques), lot16 (recette), lot17 (qualité et
  continuité), prompt11/régie (coûts IA), prompt12 (cadre HTTPS), openai
  (usage/telemetry fournisseurs), ui-pr/gameplay (UI table), beta et
  beta-13-1 (consolidation bêta + portail/ops).
- **Snapshots de release par commit** (`talevyr-beta-releases`, 43 dossiers
  SHA) : contenu figé d'un commit candidat, sans travail local ; 2 seulement
  sont en écart avec leurs voisins de comparaison.
- **Worktrees git** (`talevyr-worktrees`, 6) : branches actives de travail liées
  à `/opt/Talevyr/.git` (autonomous-gm, canonical-recall et sa base 5e00822,
  faithful-intentions, ordinary-preparation, world-consequences).
- **Supports** : `talevyr-releases` (3 builds de release + wheels),
  `talevyr-recipes` (2 recettes prompt12 figées 6463ad8/ba6f8e7),
  `talevyr-operations` (archives de validation/qualité bêta13-1, lot15/16/17
  QA, prompt10/12), `talevyr-beta-env` (environnement Python, exclu de la
  comparaison), `talevyr-releases/venv` (dépendances exclues).

## Ce qui diffère attendument

1. **Le lot de travail** est la cause principale : chaque `Talevyr-lotX` contient
   les fichiers de son lot en plus de la base commune (ex. `beta/finance*`,
   `docs/LOT14_FINANCEMENT.md` ; `tests/test_canonical_recall*`, `docs/LOT15_*`
   ; rapprochement mouvement/indices lot15 ; régie `regie.py`, `ai_costs`).
2. **Les derniers travaux du 18 novembre** (worktrees + releases 326c567/
   84163adb) expliquent les 26 écarts réels restants : correction du « rappel
   canonique » (`branch_demo/temporal_memory.py`, +8 109 o : alias de rappel
   et sélection triée par pertinence), requête provider (`engine.py` :
   `query=action_text`), services `deploy/beta` (`WorkingDirectory=@RELEASE@`
   vs chemin figé), et artefacts de recette.
3. **Les variantes d'UI table** (`table.js`, `table-ui.css/js`, `talevyr_console`)
   : 229307f/b01783d retirer les résumés « dernier passage inter-scène »,
   Talevyr-ui-pr/gameplay ajoutent la présentation de position ;
   `providers.py` (Talevyr-openai) porte l'usage/tokens OpenAI (+3,9 Ko).
4. **Les supports** n'ont par construction que des sous-ensembles du projet :
   `app/` dans talevyr-releases (moteur figé par release, 229307f antérieur),
   `qa/` dans talevyr-operations (artefacts de validation), recettes figées.

## Chiffres clés

- 1873 groupes de fichiers de code comparés (2 à 4 exemplaires retenus par
  règle « 2 plus récents, puis 2 plus lourds/plus légers ») ; 4887
  comparaisons. 26 groupes présentent un écart réel (hash/taille) ; pour tous les
  autres exemplaires retenus sont bit-à-bit identiques.
- 1 776 chemins de code absents de `Talevyr` (référence) copiés dans
  `code-absent-de-talevyr/` (1 950 fichiers avec variantes de contenu
  préservées, 32 Mo ; manifeste `donnees/copiees.json`).
- Mtime majoritairement identique depuis les copies du 11 nov. 06:22 (TALEVYR.zip)
  ; les modifications locales visibles datent du 12 au 18 nov.
  (worktrees, releases et `.gitignore` de `Talevyr`).

## Méthode et limites

Exclusions : textes (.md/.txt/.log/.rst/.pdf/.csv), `.pyc`/binaires/`.db`,
`.venv`/`venv`/`env*`, `__pycache__`, `node_modules`, `client/dist`,
`static/assets`, `credentials.json`, secrets `.env*`; un seul site par
dossier projet imbriqué (43 commits, 6 worktrees, 2 recettes, 4 sous-dossiers
de `talevyr-releases`, 14 sous-dossiers de `talevyr-operations`).
Comparaison par taille + mtime + sha256 (sans lecture des contenus) ; les
résumés d'écart sont calculés localement ligne à ligne.
Limites : seuls 2 à 4 exemplaires sont compare par fichier (règle demande) ;
les sites non retenus d'un groupe ne sont pas différenciés au-dela de la
trace d'appartenance ; `talevyr-beta-env` est un environnement Python pur, non
compare.
