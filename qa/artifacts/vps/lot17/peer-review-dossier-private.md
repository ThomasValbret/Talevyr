# Relecture indépendante des caches de préparation

Commits examinés :

- `4f6d85b8b25168ade8e73730daaf562fbe23b3d8` — champs privés provisoires de PJ.
- `d70dc4c368d3701dc3f1e988c0a60d198ec95f56` — segments compilés du dossier MJ.

**Aucun défaut bloquant trouvé dans le périmètre relu.** Aucun de ces fichiers
n’a été modifié par cette relecture.

Les deux raccordements exigent une provenance créée par le serveur et une
empreinte correspondant encore au contenu. La substitution de personnages à
la création retire le marqueur privé fourni par le client. Le remplacement ne
touche ni une partie déjà jouée, ni un brouillon sans provenance, ni les textes
explicitement édités/confirmés. Les fiches, biographies confirmées, savoirs acquis,
règles et éléments de monde restent conservés.

La mise à jour du dossier vise seulement les segments de scénario attestés et
les composites non personnalisés dont l’empreinte correspond encore. Les
archives conservent les anciennes valeurs pour diagnostic ; elles ne servent
pas de nouvelle mémoire d’acteur. Le test natif collecte les vrais paramètres
système/utilisateur remis au double fournisseur après acceptation du plan :
anciens textes privés, pistes abandonnées et événement d’archive y sont absents.
Les paramètres de modèle, de finance et les contrôles d’autorité restent ceux
des chemins existants.

Les composites explicitement personnalisés sont préservés de manière conservatrice.
Cette protection ne promet pas leur réconciliation automatique avec un nouveau
scénario. Ces réglages ne sont pas exposés par le formulaire bêta minimal et
ne font pas partie de la configuration de campagne ici qualifiée.

```sh
/opt/talevyr-beta-env/bin/python -m pytest \
 tests/test_lot17_dossier_context.py tests/test_lot17_private_frame.py \
 tests/test_lot17_opening_reference.py tests/test_lot17_preparation.py -q --tb=line
```

**26 tests réussis**, preuve `peer-review-dossier-private-tests.txt`. Fournisseurs
simulés aux frontières, handlers et captures natifs ; aucun appel payant.

Limite obligatoire du rapport : la vérification G1 réelle a révélé le résidu
compilé avant d70. Après correction, le contexte est vérifié par replay natif
déterministe. La tentative supplémentaire G2 a été refusée par une garde réelle
de l’environnement et n’a pas été exécutée. Aucun autre chemin n’a été utilisé
pour la reproduire ; cette relecture n’en constitue pas une qualification réelle.
