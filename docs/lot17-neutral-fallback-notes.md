# Lot 17 — une panne fournisseur ne crée pas de fiction

## Rupture observée

Après une reprise de l’épisode C, une réponse absente a déclenché le rendu de
continuité minimale. Il recopiait la cause technique dans le récit, ajoutait
« la pression en cours » lorsque `scene.danger` était vide et exigeait une
nouvelle décision du personnage. Sur une intention libre sans effet résolu,
l’ancien chemin pouvait aussi consommer une action et ajouter l’exposition
physique générique : son rollback n’existait que pour déplacement/possession.

## Correction bornée

- Le repli est un avis de service neutre, en français ou en anglais. Il ne
  recopie ni l’erreur technique, ni des éléments d’un ancrage privé, ni une
  pression ou une décision inventée. Il indique que la contribution reste
  enregistrée et invite à consulter son état, sans recommander un renvoi aveugle.
- Le chemin de conversation utilise le même avis. Son code de source public ne
  contient plus l’erreur technique ; celle-ci reste dans les diagnostics habilités.
- Le rollback existant couvre maintenant aussi l’intention libre non résolue,
  sans jet ni progrès, menace, effet d’objet ou blessure. Il revient avant la
  dépense d’action et l’exposition physique générique, conserve le texte reçu et
  les diagnostics, puis retourne `technical_failure / unconfirmed_response`.
- Les résultats de dés et les effets réellement établis par le moteur restent
  conservés. Un échec du texte MJ n’efface pas une réussite canonique, un progrès
  légitime, l’XP correspondante ou la possession déjà validée.
- Le reçu natif et les tentatives financières gardent leur identité. Leur rejeu
  ne provoque pas une nouvelle inférence. Aucun registre financier, engagement
  incertain ou élément de télémétrie n’est restauré ou supprimé par ce correctif.

## Vérifications

Les cinq nouveaux contrôles utilisent les handlers natifs avec capacités
légitimes, leur garde et persistance d’effets, et un fournisseur externe simulé
en panne. Ils couvrent intention libre et parole, erreurs 429/usage inconnu,
français/anglais, conservation du texte une seule fois, absence de progrès,
dépense d’action ou exposition physique fabriqués, absence de cause technique
dans la réponse joueur, et rejeu du reçu sans appel supplémentaire.

Le premier passage sur une copie isolée de l’artefact
`f9a8f2c7b26d546349ba1221e23a98efb4fdcae1` conserve cinq échecs dans
`qa/artifacts/vps/lot17/technical-fallback-before.txt`. Le contenu des services
vivants et des artefacts figés n’a pas été modifié pour cette comparaison.

Après correction, **11 contrôles ciblés réussissent** : cinq nouveaux, le témoin
de conservation du diagnostic, les régressions de déplacement/prêt non confirmés,
les deux régressions d’acquisition A (succès et résultat partiel) et le contrôle
v214 directement affecté. Ce dernier exigeait auparavant une pression et une
question de clôture dans le repli ; son attendu exige maintenant le nouvel avis
neutre. Les assertions de possession/progression/autorité demeurent inchangées.

```sh
/opt/talevyr-beta-env/bin/python -m pytest \
 tests/test_lot17_technical_fallback.py tests/test_lot17_fault_observability.py \
 tests/test_talevyr_vps_regressions.py::test_successful_seizure_with_gm_fallback_commits_holder_before_scene_closure \
 tests/test_talevyr_vps_regressions.py::test_partial_seizure_at_full_acquisition_clock_requires_canonical_effect \
 tests/test_talevyr_vps_regressions.py::test_failed_move_has_one_service_notice_and_no_invented_consequence \
 tests/test_talevyr_vps_regressions.py::test_failed_loan_provider_restores_turn_and_does_not_leave_outcome_text \
 tests/test_v214_runtime_fault_containment_role_fallback_ladders_output_validation_and_no_hard_stop_play_continuity.py::test_gm_presenter_falls_back_to_minimum_continuity_when_all_slots_fail \
 -q --tb=line
```

Les nouveaux tests configurent les données et identités isolées avant imports.
Résultat conservé : `technical-fallback-after.txt`. Aucun appel payant, aucune
écriture dans les services vivants.

## Limite de la suite historique v214

Le passage supplémentaire de tout le fichier v214 trouve un échec de fixture
`test_gm_presenter_recovers_on_alternate_slot_after_primary_failure`. Le même
test échoue sur l’artefact f9a8 antérieur à ce correctif : la fixture attend un
secours sur un autre slot alors que le budget borné arrête les réponses primaires
invalides. Ce défaut de fixture n’est ni corrigé en élargissant les appels, ni
ajouté à l’exception des six fixtures v281. Traces séparées :
`technical-fallback-v214-full.txt` et `technical-fallback-v214-baseline.txt`.

Ces contrôles qualifient le comportement en panne, pas la disponibilité d’OpenAI
ni la qualité narrative d’une réponse réelle réussie.
