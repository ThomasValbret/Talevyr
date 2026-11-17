# Lot 15 — déplacement : diagnostic borné

Référence : `f638249f6e20642bc7cde1107bbd9bc89078196d`. La capture réelle du lot 14 vient de l’application `59c3f03d693f035502fb71c3c451b038686b7429`. Le module `state_changes.py` est identique entre ces deux contenus (empreinte dans les preuves). Aucun appel fournisseur nouveau.

## Reproduction et cause

La troisième contribution est bien classée `move`, physique, avec changement demandé `move`. Sa proposition donne une destination « route de Gué des cendres », alors que la déclaration parle de « route connue vers Gué des cendres ». Le rapprochement textuel existant refuse cette destination (`Destination absente ou imprécise.`). Il ne consulte aucun catalogue de lieux. Le récit confirme un départ, et dit explicitement que le personnage n’est pas encore arrivé. Ce refus légitime reste inchangé : l’hypothèse historique d’un catalogue incomplet n’est pas confirmée.

Un témoin **modifié manuellement** remplace seulement la destination proposée par le nom littéral demandé. Il démontre alors un défaut local distinct : avant correction, une citation de départ suffisait à changer la position malgré la non-arrivée racontée. Il ne s’agit ni de la réponse historique inchangée, ni d’une nouvelle génération. Le validateur corrigé refuse cette proposition, sans mutation. L’amorce demande désormais explicitement une arrivée établie et interdit de transformer un départ en destination intermédiaire inventée.

La cinquième réponse historique, qui confirme réellement l’arrivée, reste acceptée. Seul le personnage concerné change de position. Les noms présents dans les preuves ne sont utilisés dans aucune condition applicative.

## Contrat maintenu

La proposition `move` conserve ses champs et les contrôles existants : intention, acteur, destination compatible, citation du récit publié et validation atomique. Une confirmation d’arrivée affirmative doit se rapporter au bon acteur et à la destination. Le parcours guidé jusqu’à un point final déjà couvert par les régressions reste possible. Une question ou un projet futur ne devient pas une action ; une phrase affirmative suivie d’une question distincte reste une déclaration exploitable.

Ce contrôle est un contrat textuel borné, pas un validateur universel de vérité, d’itinéraires ou de sémantique. Il ne change ni la géographie ni les positions historiques et ne transforme pas les refus historiques en déplacements. La résolution des règles et les habilitations restent celles du moteur.

## Preuves et commande

Les captures complètes d’état restent privées sous `/var/lib/talevyr-lot15/movement/`. Les JSON expurgés `qa/artifacts/vps/lot15/movement-{before,after,captured-arrival}.json` publient la proposition, la classification, les décisions, les empreintes et l’absence de mutation des autres positions. Ils sont des replays du vrai parseur, normaliseur et validateur sur copies d’état ; le parcours public complémentaire relève de la recette intégrée du lot.

```sh
/opt/talevyr-beta-env/bin/python qa/lot15_movement_recipe.py \
  --capture /var/lib/talevyr-lot15/movement/captured-input.json \
  --runtime /var/lib/talevyr-lot15/movement/fixed-runtime \
  --output after.json --manual-endpoint 'Gué des cendres'
```

Pour reproduire l’avant, fournir `--source /var/lib/talevyr-lot15/movement/baseline-source` (archive Git exacte de la référence) et un runtime distinct. Pour l’arrivée capturée acceptée, fournir `captured-accepted-input.json` sans `--manual-endpoint`. Les variables de données et d’identité sont fixées avant import, les inférences sont suspendues et aucun fichier historique n’est ouvert par la recette.

Vérifications ciblées : `tests/test_lot15_movement.py` **37 réussis** ; régressions VPS `-k 'move or follow or destination or travel'` avec les deux contrôles historiques de preuve/compagnons **24 réussis** ; assertions du lot 12 (`refusal_quote`, `later_affirmative`, `routine_actions`) **9 réussis**. Les journaux sont conservés dans le répertoire privé de recette. Un premier échec d’implémentation du nouveau contrôle (positions de noms) y est conservé, puis corrigé ; il ne représente pas un défaut du contenu de référence.
