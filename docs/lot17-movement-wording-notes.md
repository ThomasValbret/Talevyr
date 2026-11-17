# Lot 17 — déclaration naturelle de déplacement

Le premier texte de déplacement de Bob, commençant par « Je quitte le banc »,
était déjà reconnu. La réponse fournisseur décrivait une observation du jardin,
avec `state_changes: []`, sans preuve d’arrivée. Elle ne permet donc pas de
modifier canoniquement sa position. Ce refus reste légitime : il n’est pas
présenté comme réparé par un assouplissement de validation.

Bob a ensuite choisi explicitement une nouvelle formulation : « Je me déplace
jusqu’aux premières planches du jardin bas. » Cette forme présente et affirmative
était classée `freeform`, et `requested_change` ne la reconnaissait pas comme
déplacement. Le défaut lexical est reproduit avant correction dans
`qa/artifacts/vps/lot17/movement-before.txt`.

Le correctif ajoute un indice lexical partagé pour « je me déplace » et
« je me dirige », suivis d’une direction explicite (`jusqu’à/au/aux`, `vers`,
`à/au/aux`, `en direction de`) et éventuellement d’un adverbe courant. Le filtre
existant d’assertion continue d’exclure question, négation, futur, propos cités
et autre acteur. Ce n’est ni un analyseur général du français ni une preuve
d’arrivée.

Les contrôles du moteur demeurent identiques : destination compatible avec la
déclaration, proposition `move`, preuve d’arrivée affirmative dans la narration
publiée pour le bon acteur, absence de déplacement d’un autre PJ. Une réponse
sans proposition de déplacement ne modifie toujours pas la position.

```sh
DB_PATH=/var/lib/talevyr-lot17/movement-tests/game.sqlite \
TALEVYR_BETA_ROOT=/var/lib/talevyr-lot17/movement-tests/control \
TALEVYR_REGIE_DB=/var/lib/talevyr-lot17/movement-tests/diagnostics.sqlite \
TALEVYR_CREDENTIALS_FILE=/var/lib/talevyr-lot17/movement-tests/no-credentials.json \
TALEVYR_INFERENCE_PAUSED=1 /opt/talevyr-beta-env/bin/python -m pytest \
 tests/test_lot17_asserted_movement.py tests/test_lot15_movement.py -q --tb=line
```

Résultat après correction : **52 tests réussis**, dont quinze ciblés et les
37 contrôles de déplacement du lot 15. Le cas positif inclut d’autres lieux et
une autre forme verbale. Preuve : `qa/artifacts/vps/lot17/movement-after.txt`.
Ces tests emploient le vrai validateur sur des états isolés en mémoire. Ils ne
prouvent pas qu’un fournisseur réel produira toujours une proposition valable.
Aucun appel fournisseur, aucune écriture sur les données vivantes.
