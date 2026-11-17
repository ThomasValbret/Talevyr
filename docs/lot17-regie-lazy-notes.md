# Lot 17 — consulter une archive de régie sans charger toute la campagne

## Défaut et périmètre

La recette intégrée a rencontré une interruption du moteur sous sa limite
inchangée de 768 MiB pendant la lecture autorisée de la régie. L’ancien
`regie.bundle` décodait toutes les captures d’état et tous les gros échanges,
puis le portail filtrait le résultat. Sa compréhension de dictionnaire pouvait
même décoder plusieurs fois une capture partagée par plusieurs étapes.

Le correctif porte sur le chemin **bêta**. Le contrat historique de
`regie.bundle(sid, run)` reste disponible ; les services historiques ne sont pas
mis à jour. Aucun stockage n’est supprimé, aucun plafond mémoire n’est relevé,
aucune nouvelle infrastructure n’est introduite.

## Lecture ciblée

- Le RPC privé reçoit `compact=true`, `run` et `step`, encodés par le portail.
  Le serveur vérifie toujours les droits narratifs avant et après ses lectures.
  Son défaut bêta est compact, y compris pour l’ancien chemin `/audit` ; le
  contrat complet reste seulement une option explicite du RPC privé.
- SQLite extrait seulement la provenance légère des étapes pour la chronologie.
  Un instant explicite, ou le dernier instant natif disponible, est choisi avant
  le décodage du gros payload et des captures avant/après. Les identifiants de
  captures sont dédupliqués **avant** le décodage.
- Les tentatives financières restent lues dans leur registre autoritaire. Seuls
  les échanges de l’instant sélectionné sont décodés ; les autres fournissent
  des métadonnées pour l’index. Un instant de transport dépourvu de capture
  fictionnelle est affiché comme tel, sans inventer un état historique.
- La réponse bêta contient `timeline` (index), `steps` (au plus un détail),
  `selectedStep`, les seules captures liées, tentatives et annotations de cet
  instant. Le nombre de tentatives respecte le filtre d’exécution. Aucun jeu,
  génération ni événement fictionnel n’est déclenché par ces lectures.

## Interface et export

Chaque sélection d’un autre instant refait une lecture autorisée. La réponse
tardive d’une ancienne sélection, branche ou exécution ne remplace pas la vue
courante. Un refus courant retire les données et désactive l’export ; un refus
tardif d’un ancien contexte ne détruit pas une nouvelle vue autorisée.

Les boutons exportent **l’instant sélectionné et son index chronologique**, en
HTML autonome ou JSON. Ils n’annoncent plus un export intégral de toutes les
captures. Dans le fichier autonome, un autre instant est indiqué « capturé non
inclus dans cet export », sans requête réseau, sans le présenter à tort comme
« non capturé » et sans reconstruire son passé depuis un état courant.
L’annotation reste une écriture explicite de diagnostic séparée de la fiction.

## Preuves ciblées

```sh
TALEVYR_LOT17_LAZY_PROOF=/opt/Talevyr-lot17/qa/artifacts/vps/lot17/regie-lazy-memory.json \
/opt/talevyr-beta-env/bin/python -m pytest \
 tests/test_lot17_regie_lazy.py tests/test_beta_regie14.py -q --tb=line
NODE_PATH=/tmp/talevyr-qa-jsdom26/node_modules \
node --test qa/test_lot17_regie_lazy.cjs
node qa/lot14_regie_ui.cjs qa/artifacts/vps/lot17/regie-lazy-chromium-fixture.json
```

Résultats : **16 tests Python**, **5 contrôles DOM**, et contrôles Chromium
aux largeurs **1280 et 390 px** réussis. Les sessions, droits et bases du portail
sont réels dans les tests d’autorité ; son RPC moteur est alors une fixture
déclarée. Le contrôle Chromium utilise des captures HTTP explicitement simulées,
pas le domaine public ni une observation authentifiée extérieure.

L’archive SQLite synthétique mesure **132 296 704 octets**, avec 110 captures
d’état d’environ 1 Mo et 110 payloads HTTP d’environ 200 ko. La lecture sélectionnée
ne décode que **deux gros JSON** : un payload et une capture avant/après identique,
dédupliquée. Le pic Python mesuré est **2 463 599 octets**, sous la garde du test
de 20 Mo. Il s’agit de `tracemalloc`, pas d’une mesure de RSS du conteneur.
La vérification intégrée du moteur Docker et de sa mémoire reste distincte.

Preuves sous `qa/artifacts/vps/lot17/` : `regie-lazy-memory.json`,
`regie-lazy-python.txt`, `regie-lazy-dom.txt`, `regie-lazy-chromium-fixture.json`.
Les refus pour organisateur/joueur et la révocation MJ pendant le RPC continuent
d’être couverts. Aucun appel fournisseur ni écriture sur les services vivants
n’a été effectué pour ces contrôles.
