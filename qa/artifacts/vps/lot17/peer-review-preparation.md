# Relecture ciblée de la préparation — lot 17

Contenu relu : différentiel applicatif `9207896732902ba1b84ddb60f999d5337cf0eef2`
→ `f9a8f2c7b26d546349ba1221e23a98efb4fdcae1` (HEAD documentaire `3e816a6`).
Cette relecture porte sur les modifications de préparation écrites par
l’intégrateur, distinctes des correctifs de contributions/déplacement relus ici.

Aucun défaut bloquant trouvé dans ces chemins :

- Le formulaire transmet le brief borné et le style d’ouverture. Le handler
  garde le contrôle d’organisation actuel ; ces champs ne donnent ni droit MJ,
  ni choix arbitraire de modèle, de fournisseur ou de secret.
- Le brief persiste puis parvient aux trois vrais constructeurs de prompts.
  Son empreinte ne change que le plan et ses dépendances ; les empreintes sans
  brief restent compatibles. Les tâches de monde et de règles restent réutilisables.
- Le contrat d’ouverture reprend l’identité et les alias acceptés. Une proposition
  de sous-lieu incompatible reste conservée sans mutation de canon. La réparation
  de brouillon exige la provenance exacte et refuse toute partie déjà jouée.
- Le marqueur privé est créé côté moteur. Un marqueur fourni avec un personnage
  est retiré ; seuls les champs provisoires dont l’empreinte correspond encore
  sont invalidés. Biographie confirmée, fiche, données privées explicitement
  rédigées, crochet privé choisi et connaissances acquises sont préservés.
- Les anciennes valeurs sont archivées comme diagnostic. Elles sont absentes
  de la projection joueur et ne ressurgissent pas lors d’une réédition de
  biographie. Une nouvelle assertion exerce aussi les **vrais constructeurs**
  d’ouverture et de contexte MJ : le texte privé archivé et son événement
  d’invalidation y sont absents, tandis que la biographie confirmée reste présente.

Vérification :

```sh
/opt/talevyr-beta-env/bin/python -m pytest \
 tests/test_lot17_preparation.py tests/test_lot17_opening_reference.py \
 tests/test_lot17_private_frame.py -q --tb=line
```

**18 tests réussis**, données et identités isolées avant import par les recettes.
Trace : `peer-review-preparation-tests.txt`. Fournisseurs simulés ; aucun appel
payant et aucune manipulation des services vivants.

Cette relecture ne qualifie ni tous les genres, ni la qualité d’un fournisseur,
ni l’affichage navigateur. Le défaut distinct de repli narratif constaté pendant
l’épisode C reste traité séparément et ne saurait être couvert par ce résultat.
