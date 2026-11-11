# JDR paper-first play shell guide

## Goal

This pass reduces the default play surface so the table looks like a paper-first JDR shell instead of a lab console.

The normal live loop remains:

- free declaration or spoken line
- MJ/runtime arbitration
- optional roll request
- visible player roll on the table
- resolution
- narration

## What changed

### 1. Setup is no longer always shown during live play

When a session is active, the campaign studio is hidden by default.
It can still be reopened explicitly through the play-shell toggle.

### 2. Optional play aids are folded

The composer now keeps only the primary speaker selector and the free text box visible by default.

Structured aid, mechanical target, addressed-to selector, and quick-roll shortcuts remain available, but inside a folded `Optional play aids` panel.

This keeps the free declaration path visually primary.

### 3. Table details and regie are separated from normal play

The shell now distinguishes three layers:

- paper-first play surface
- optional table details
- optional regie / debug surfaces

Normal play keeps transcript, declaration, and dice tray visible.
Cast lists, lobby tools, sync inspection, save slots, sketches, GM regie, NPC regie, and debug remain accessible, but are hidden by default.

### 4. Context gating is stricter

The play shell now hides blocks when they are not useful:

- initiative is hidden in free scenes
- clocks are hidden when no active clock pressure is present
- objective / danger / tags are hidden when absent
- last resolution is hidden until something meaningful has been resolved

## Design rule

The play shell should only show:

- what is active now,
- what is genuinely usable now,
- and what supports paper-like play rather than menu-driven play.

## What remains intentionally available

This pass does **not** remove advanced controls from the product.
It only moves them behind explicit toggles so the normal table surface stays readable.


## Width and overflow discipline

The shell no longer keeps a phantom second column before launch.

That means:

- pre-launch setup now uses a single bounded main column,
- the live split setup/table layout appears only when setup is explicitly reopened during play,
- the top-right navigation cluster is arranged deliberately instead of wrapping opportunistically,
- and advanced prep rows now clamp long controls instead of letting them leak horizontally.

## Right rail actor readability

The live table still exposes cast inspection, but actor cards are no longer forced to print raw stats JSON.

The shell now prefers:

- compact vitals,
- labelled detail rows only when data is present,
- and bounded stat pills for quick reading at the table.


## AI director slot readiness summary

The prep workshop and the live regie now expose a small slot-readiness summary.

This summary helps separate:

- slots that are active now,
- standby slots,
- cold or probably-cold slots,
- and slots blocked by missing configuration.

The prep-side version stays intentionally bounded.
It can reason about routing and warm-intent, but it does not pretend to know server-side credential truth before runtime.

## AI director slot reachability distinction

The shell now also separates a small **launch-only reachability truth** from a small **runtime single-probe truth**.

This matters because a slot can be:

- configured but not yet probed,
- credential-ready but intentionally unprobed,
- reachable by one bounded runtime probe,
- or unreachable right now.

The shell still refuses to become a monitoring console.
So these summaries stay intentionally short:

- no continuous polling,
- no fake health dashboard,
- no latency promises,
- and no claim that a reachable endpoint is automatically warm or good.

## Generic waiting truth without model leakage

The live `/play` surface may now show a small waiting banner when a bounded generation/update takes long enough to matter.

This banner is intentionally generic.
It may say things like:

- `Le MJ prépare la suite…`
- `Le monde résout le jet…`
- `Actualisation de la scène…`

It must **not** name:

- the hidden LLM,
- the provider,
- or the model identifier.

The goal is to reflect that the table is waiting, without breaking the paper-first surface into a telemetry console.


## Turn wait-state truth

The play shell now distinguishes three bounded waiting situations:

- a **grace window** that stays invisible,
- a **perceptible/sustained wait** that may show a small in-fiction waiting banner,
- and a **soft stall watch** when the delay becomes long enough to deserve a gentler truth signal.

This still avoids:

- model names,
- provider names,
- progress bars,
- ETAs,
- and fake loading telemetry.

The shell should acknowledge waiting without rigidifying the table.

## Long-wait continuity nudges stay bounded

When a generation delay becomes long enough to be noticeable, the shell may now acknowledge two extra truths:

- the current turn still belongs to the same owner,
- and after a longer wait, at most one **very light continuity nudge** may become justifiable.

But the play surface still refuses to become technical or rigid.

That means:

- no fake turn advance,
- no hidden progression bar,
- no claim that the model has already finished,
- and no administrative language taking over the fiction.

The normal table-facing surface therefore stays light:

- first, silence for very short waits,
- then a minimal wait cue,
- and only later a slightly stronger hint that continuity is still being held without pretending the turn has moved on.

## Micro-nudges stay brief and non-repetitive

When a long wait makes a very light continuity nudge justifiable, the shell now prefers:

- one very short diegetic line,
- no technical explanation,
- and no repetition loop.

If the same micro-nudge would repeat too soon, the shell falls back to the ordinary wait surface instead of re-announcing the same phrase.


## Scene-aware micro-nudge cooldown

The play shell now keeps a very small local history of recent micro-nudges per scene.

This is not surfaced as a console.
Its only purpose is to avoid a wait surface that would pulse too often with tiny repeated lines.

So after long waits:

- a first bounded micro-nudge may still appear,
- a slightly different cause may later justify one varied line,
- but repeated same-scene nudges are now suppressed if they would become rhythmic.

## Shared wait texture across play and table

The branch now keeps `/play` and `/table` on one shared wait-texture policy.

This means:

- both surfaces draw from the same bounded line bank,
- both surfaces prefer one active hint owner at a time,
- and the shell avoids piling up multiple wait explanations at once.

The result stays paper-first:

- the table can still feel that the game is waiting,
- but without the two surfaces developing different little “voices” for the same delay.

## Shared wait-texture reset
The play shell now also honors a shared wait-texture reset rule. A scene that truly breaks does not keep speaking with the previous scene's wait voice. A lighter continuity boundary can dissolve the old wait voice without forcing a large reset.


## MJ cockpit readability without table spillover

The operator-facing `/play` shell now carries a bounded **cockpit distribution snapshot** for the AI director workshop and GM regie.

This snapshot is there to help the operator read:

- role concentration,
- slot pressure,
- bounded fallback posture,
- and fragile mappings.

It is intentionally kept on the operator side.
It must not turn the ordinary table surface into an AI console.



## MJ cockpit write-back seam

The paper-first play surface still stays separate from operator routing controls.

Cockpit repair actions are available only on MJ/operator surfaces and remain staged until the operator explicitly applies runtime changes.

So the branch can support bounded routing correction without leaking cockpit chatter into ordinary play.

## Cockpit repair preview stays out of the table

The branch now allows the MJ/operator cockpit to preview staged routing repairs and their likely warning deltas.

This remains a cockpit-only surface.
The ordinary table surface does not expose:

- staged repair previews,
- warning-delta previews,
- or cockpit write-back reasoning.

This keeps the play surface paper-first even as the operator cockpit becomes more explicit.


## Cockpit-only repair previews

Role-distribution and pressure-redistribution previews for staged AI routing repairs remain operator-facing only in the MJ cockpit. They do not appear on the ordinary table surface.

## Single-glance seam flow stays cockpit-only

The `/play` shell may now show a compact staged/commit/reread seam flow for the MJ/operator cockpit.

This is still cockpit-only and does not appear on `/table`.


## v233 — cockpit seam compression, single-glance staged/commit/reread flow, and no-cockpit-bloat discipline
- version / date: v233 / 2026-04-24
- intention réelle: rendre la couture staged -> commit -> reread lisible d’un seul regard côté cockpit MJ, sans ajouter une nouvelle couche bavarde ni réouvrir la table.
- hypothèse de travail: v226-v232 ont déjà séparé correctement write-back, preview, priority, commit seam, acknowledgement et reread ; la faiblesse restante est surtout une dispersion de lecture côté opérateur.
- état d’ancrage dans l’existant:
  - les surfaces détaillées cockpit existent déjà et restent vraies ;
  - v233 ne les remplace pas, il ajoute une compression bornée au-dessus.
- fichiers touchés:
  - `branch_demo/cockpit_seam_flow_truth.py`
  - `branch_demo/engine.py`
  - `branch_demo_static/play.html`
  - `branch_demo_static/play-assets/play.js`
  - `tests/test_v233_cockpit_seam_compression_single_glance_flow_and_no_cockpit_bloat_discipline.py`
  - `docs/jdr_cockpit_seam_compression_single_glance_staged_commit_reread_flow_and_no_cockpit_bloat_discipline_guide.md`
  - `docs/jdr_ai_runtime_orchestration_guide.md`
  - `docs/jdr_paper_first_play_shell_guide.md`
  - `docs/jdr_lab_notebook.md`
  - `v233_cockpit_seam_compression_single_glance_staged_commit_reread_flow_and_no_cockpit_bloat_discipline_pass_report.md`
- décisions prises:
  - nouvelle surface bornée `seamFlowDiscipline` / `seamFlowRows` ;
  - compression limitée à un petit nombre de lignes ;
  - les blocs détaillés restent autoritatifs si inspection plus fine nécessaire ;
  - aucune fuite vers `/table`.
- refus explicites / choses non ajoutées:
  - pas de suppression brutale des blocs cockpit existants ;
  - pas de monitoring ;
  - pas de signal de succès runtime ;
  - pas de simulation supplémentaire.
- tests exécutés et résultats:
  - `python -m py_compile branch_demo/cockpit_seam_flow_truth.py branch_demo/engine.py tests/test_v233_cockpit_seam_compression_single_glance_flow_and_no_cockpit_bloat_discipline.py`
  - `node --check branch_demo_static/play-assets/play.js`
  - `pytest -q tests/test_v233_cockpit_seam_compression_single_glance_flow_and_no_cockpit_bloat_discipline.py`
    - résultat: `3 passed`
  - voisinage cockpit/régie v225-v232
    - résultat: `29 passed`
- régressions rencontrées et corrections:
  - premier patch JS trop agressif: la ligne de flow staged était rendue puis immédiatement vidée dans les handlers de stage ; correction par retrait du clear redondant ;
  - oubli initial du rendu live regie principal ; corrigé avant validation.
- état obtenu en fin de passe:
  - le cockpit peut maintenant montrer la couture staged -> commit -> reread d’un seul regard ;
  - les détails restent disponibles sans être la seule porte d’entrée ;
  - la table n’en voit rien.
- prochaine faiblesse structurelle identifiée:
  - la prochaine faiblesse n’est plus la lecture du seam lui-même, mais le **choix du bon bloc détaillé à ouvrir ensuite** après lecture du flow compact.


## v234 — cockpit detail-opening guidance, seam-followup targeting, and no-section-hunting discipline
- version / date: v234 / 2026-04-24
- intention réelle: après la compression du seam staged → commit → reread en un seul regard, réduire la chasse aux sections cockpit en indiquant quel bloc détaillé mérite d’être ouvert en premier.
- hypothèse de travail: v233 rend déjà la couture lisible d’un seul coup d’œil ; une petite couche supplémentaire peut seulement cibler le **premier bon bloc détaillé** sans transformer le cockpit en assistant procédural.
- état d’ancrage dans l’existant:
  - les couches cockpit v225–v233 existent déjà ;
  - la table ne doit pas voir ce guidage ;
  - la passe doit rester cockpit-only et s’appuyer sur la vérité déjà calculée (`repairPriorityRows`, `commitSeamRows`, `postCommitRows`, `postCommitRereadRows`, `seamFlowRows`).
- fichiers touchés:
  - `branch_demo/cockpit_detail_opening_truth.py`
  - `branch_demo/engine.py`
  - `branch_demo_static/play.html`
  - `branch_demo_static/play-assets/play.js`
  - `tests/test_v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline.py`
  - `docs/jdr_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline_guide.md`
  - `docs/jdr_ai_runtime_orchestration_guide.md`
  - `docs/jdr_lab_notebook.md`
  - `v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline_pass_report.md`
- décisions prises:
  - nouvelle surface bornée `detailOpeningDiscipline` / `detailOpeningRows` ;
  - ciblage simple du premier bloc utile : `reread` après post-commit, `preview` tant que le seam reste staged ;
  - aucune fuite de cette couche vers `/table` ;
  - pas de workflow imposé, seulement un pointeur de follow-up.
- refus explicites / choses non ajoutées:
  - pas de wizard cockpit ;
  - pas d’auto-expansion de sections ;
  - pas de click path forcé ;
  - pas de signal de succès runtime ;
  - pas de nouvelle surface table-facing.
- tests exécutés et résultats:
  - `python -m py_compile branch_demo/cockpit_detail_opening_truth.py branch_demo/engine.py tests/test_v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline.py` → OK
  - `node --check branch_demo_static/play-assets/play.js` → OK
  - `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline.py` → `3 passed, 1 warning`
  - `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v225_mj_cockpit_audit_ai_distribution_truth_routing_readability_and_bounded_operator_clarity.py tests/test_v226_cockpit_writeback_discipline_bounded_routing_repair_actions_and_no_accidental_runtime_thrash.py tests/test_v227_cockpit_staged_repair_preview_truth_warning_delta_preview_and_no_fake_outcome_guarantee_discipline.py tests/test_v228_cockpit_staged_repair_role_distribution_preview_pressure_redistribution_and_no_fake_runtime_simulation.py tests/test_v229_staged_repair_priority_ranking_operator_effort_value_hints_and_no_fake_optimal_repair_discipline.py tests/test_v230_cockpit_staged_repair_commit_seam_clarity_explicit_next_step_contract_and_no_implicit_live_apply_discipline.py tests/test_v231_cockpit_post_commit_acknowledgement_truth_staged_state_clearing_and_no_fake_runtime_success_signal.py tests/test_v232_post_commit_reread_guidance_bounded_runtime_truth_focus_and_no_auto_verification_discipline.py tests/test_v233_cockpit_seam_compression_single_glance_flow_and_no_cockpit_bloat_discipline.py` → `32 passed, 1 warning`
- régressions rencontrées et corrections:
  - aucun retour arrière structurel ; la principale vigilance a porté sur le fait de ne pas dupliquer la logique détaillée déjà présente dans les sections ciblées ;
  - correction locale côté JS pour exposer un fallback calculé si la couche n’est pas encore présente dans un vieux snapshot.
- état obtenu en fin de passe:
  - le cockpit peut maintenant dire quel bloc détaillé ouvrir en premier après la vue “single glance” ;
  - l’opérateur n’a plus besoin de chasser parmi plusieurs sections voisines ;
  - la couche reste bornée, cockpit-only, et n’implique aucun succès runtime.
- prochaine faiblesse structurelle identifiée:
  - le prochain manque n’est plus “quel bloc ouvrir ?” mais “comment expliquer brièvement **pourquoi** ce bloc est prioritaire sans dupliquer son contenu ni rajouter trop de texte”.


## v235 — cockpit why-this-first restraint, bounded reason text, and no-detail-duplication discipline
- version / date: v235 / 2026-04-24
- intention réelle: après avoir comprimé la couture staged → commit → reread puis indiqué quel bloc ouvrir en premier, réduire le dernier reliquat de duplication en disant sobrement **pourquoi ce bloc d’abord** sans recopier son contenu.
- hypothèse de travail: v234 donne déjà la bonne cible de follow-up ; une petite couche supplémentaire suffit pour fournir un motif court et utile, à condition de rester cockpit-only et de ne pas reformuler tout le bloc détaillé.
- état d’ancrage dans l’existant:
  - v233 a déjà comprimé la couture en lecture single-glance ;
  - v234 a déjà ciblé le premier bloc détaillé à ouvrir ;
  - v235 ne doit plus toucher qu’au **texte de raison** associé à ce ciblage.
- fichiers touchés:
  - `branch_demo/cockpit_why_this_first_truth.py`
  - `branch_demo/engine.py`
  - `branch_demo_static/play-assets/play.js`
  - `tests/test_v235_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline.py`
  - `docs/jdr_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline_guide.md`
  - `docs/jdr_ai_runtime_orchestration_guide.md`
  - `docs/jdr_lab_notebook.md`
  - `v235_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline_pass_report.md`
- décisions prises:
  - ajout d’une surface bornée `whyThisFirstDiscipline` / `whyThisFirstRows` ;
  - reasons courts, déterministes et cockpit-only ;
  - rendu follow-up resserré en `Open X first.` + `Why first: ...` ;
  - refus explicite de recopier le contenu du bloc détaillé dans le motif.
- refus explicites / choses non ajoutées:
  - pas de nouveau panneau cockpit ;
  - pas de wizard de follow-up ;
  - pas de duplication du contenu preview / reread / summary ;
  - pas de fuite vers `/table`.
- tests exécutés et résultats:
  - `python -m py_compile branch_demo/cockpit_why_this_first_truth.py branch_demo/engine.py tests/test_v235_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline.py` → OK
  - `node --check branch_demo_static/play-assets/play.js` → OK
  - `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v235_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline.py` → `3 passed, 1 warning`
  - `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v233_cockpit_seam_compression_single_glance_flow_and_no_cockpit_bloat_discipline.py tests/test_v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline.py` → `11 passed, 1 warning`
- régressions rencontrées et corrections:
  - aucune régression fonctionnelle sur le voisinage cockpit/régie ;
  - le point principal était de ne pas recréer du bruit en ajoutant encore un bloc visible ; correction par réutilisation du bloc follow-up existant plutôt que par ajout d’une nouvelle section.
- état obtenu en fin de passe:
  - le cockpit sait maintenant dire pourquoi un bloc doit être ouvert en premier ;
  - ce motif reste court et distinct du contenu détaillé du bloc ;
  - la surface cockpit gagne en clarté sans prendre plus de place visible.
- prochaine faiblesse structurelle identifiée:
  - le prochain manque n’est plus le motif d’ouverture, mais la capacité à garder cette guidance **stable** quand plusieurs raisons légitimes se disputent le même follow-up sans faire osciller le cockpit d’un rafraîchissement à l’autre.

## v236 — cockpit followup stability hints, tie-break restraint, and no-guidance-oscillation discipline
- version / date: v236 / 2026-04-24
- intention réelle: ajouter une petite couche de stabilité sur la guidance cockpit “quoi ouvrir ensuite”, pour éviter qu’un opérateur relise ou rebalaye le cockpit dès que deux follow-ups bornés sont proches l’un de l’autre.
- hypothèse de travail: v233–v235 fournissent déjà un seam single-glance, une cible de follow-up et une raison courte ; il suffit donc d’ajouter un **indice de stabilité** sur ce premier follow-up au lieu d’ouvrir un nouveau panneau ou un nouveau workflow.
- état d’ancrage dans l’existant:
  - le seam staged → commit → reread existe déjà ;
  - la guidance de détail et le “why this first” existent déjà ;
  - la passe doit seulement décider si le premier follow-up est assez stable ou s’il n’est qu’un tie-break borné.
- fichiers touchés:
  - `branch_demo/cockpit_followup_stability_truth.py`
  - `branch_demo/engine.py`
  - `branch_demo_static/play-assets/play.js`
  - `tests/test_v236_cockpit_followup_stability_hints_tie_break_restraint_and_no_guidance_oscillation_discipline.py`
  - `docs/jdr_cockpit_followup_stability_hints_tie_break_restraint_and_no_guidance_oscillation_discipline_guide.md`
  - `docs/jdr_ai_runtime_orchestration_guide.md`
  - `docs/jdr_lab_notebook.md`
  - `v236_cockpit_followup_stability_hints_tie_break_restraint_and_no_guidance_oscillation_discipline_pass_report.md`
- décisions prises:
  - nouvelle couche compacte `followupStability` ;
  - états utiles retenus: `stable_first_target` et `bounded_tie_break` ;
  - pas de nouveau panneau cockpit ;
  - rendu injecté dans le bloc follow-up existant ;
  - règle explicite de restraint: ne pas osciller entre sections sans changement de vérité courant.
- refus explicites / choses non ajoutées:
  - pas de méta-workflow cockpit ;
  - pas de nouveau système de scoring ;
  - pas de guidance “optimale” ;
  - pas de fuite vers la table ;
  - pas de duplication du contenu détaillé des blocs déjà existants.
- tests exécutés et résultats:
  - `python -m py_compile branch_demo/cockpit_followup_stability_truth.py branch_demo/engine.py tests/test_v236_cockpit_followup_stability_hints_tie_break_restraint_and_no_guidance_oscillation_discipline.py` → OK
  - `node --check branch_demo_static/play-assets/play.js` → OK
  - `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v236_cockpit_followup_stability_hints_tie_break_restraint_and_no_guidance_oscillation_discipline.py` → `3 passed, 1 warning`
  - `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v233_cockpit_seam_compression_single_glance_flow_and_no_cockpit_bloat_discipline.py tests/test_v234_cockpit_detail_opening_guidance_seam_followup_targeting_and_no_section_hunting_discipline.py tests/test_v235_cockpit_why_this_first_restraint_bounded_reason_text_and_no_detail_duplication_discipline.py` → `14 passed, 1 warning`
- régressions rencontrées et corrections:
  - aucune régression fonctionnelle ciblée ;
  - le point principal était le risque de bruit cockpit ; correction par intégration de l’indice de stabilité dans le bloc follow-up existant au lieu d’ouvrir une nouvelle surface.
- état obtenu en fin de passe:
  - le cockpit peut maintenant indiquer si le premier follow-up est réellement stable ou seulement un tie-break borné ;
  - l’opérateur a moins besoin de rescanner les mêmes sections ;
  - la guidance reste compacte et ne fuit pas vers la table.
- prochaine faiblesse structurelle identifiée:
  - la faiblesse suivante n’est plus “est-ce stable ?”, mais la manière de garder l’ensemble de ces micro-guidances cockpit lisible et hiérarchisé sans recréer un nouveau bloc de méta-navigation.


## v237 — cockpit stale-truth visibility, snapshot age hints, and no-fake-freshness discipline
- version / date: v237 / 2026-04-24
- intention réelle: ajouter une couche très bornée d’honnêteté sur l’âge du snapshot cockpit MJ, pour éviter que l’opérateur traite automatiquement le cockpit visible comme “encore frais”.
- hypothèse de travail: après les passes v233–v236, le cockpit est plus lisible, mais justement plus susceptible d’être relu comme vérité encore actuelle. Une seule couche d’âge de snapshot suffit sans créer de monitoring.
- état d’ancrage dans l’existant:
  - passe branchée sur `operatorCockpit` et la summary cockpit existante ;
  - aucune réouverture de la table, des wait voices, ni des flows staged/commit/reread.
- fichiers touchés:
  - `branch_demo/cockpit_stale_truth_visibility.py`
  - `branch_demo/engine.py`
  - `branch_demo_static/play-assets/play.js`
  - `tests/test_v237_cockpit_stale_truth_visibility_snapshot_age_hints_and_no_fake_freshness_discipline.py`
  - `docs/jdr_cockpit_stale_truth_visibility_snapshot_age_hints_and_no_fake_freshness_discipline_guide.md`
  - `docs/jdr_ai_runtime_orchestration_guide.md`
  - `docs/jdr_lab_notebook.md`
  - `v237_cockpit_stale_truth_visibility_snapshot_age_hints_and_no_fake_freshness_discipline_pass_report.md`
- décisions prises:
  - nouvelle couche bornée `staleTruthDiscipline` / `staleTruthRows` ;
  - ajout d’un `snapshotBuiltAt` dans `operatorCockpit` ;
  - ajout d’un `committedAt` dans l’ack de commit explicite cockpit ;
  - rendu de la hint d’âge de snapshot seulement dans le résumé cockpit opérateur.
- refus explicites / choses non ajoutées:
  - pas de métrique live ;
  - pas de polling ;
  - pas de promesse de fraîcheur runtime ;
  - pas de fuite vers `/table`.
- tests exécutés et résultats:
  - `python -m py_compile branch_demo/cockpit_stale_truth_visibility.py branch_demo/engine.py tests/test_v237_cockpit_stale_truth_visibility_snapshot_age_hints_and_no_fake_freshness_discipline.py` → OK ;
  - `node --check branch_demo_static/play-assets/play.js` → OK ;
  - `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v237_cockpit_stale_truth_visibility_snapshot_age_hints_and_no_fake_freshness_discipline.py` → `3 passed, 1 warning` ;
  - voisinage cockpit/régie v233–v236 → `17 passed, 1 warning`.
- régressions rencontrées et corrections:
  - aucune régression fonctionnelle détectée ;
  - le point sensible était d’éviter toute formulation trop forte du type “fresh”, corrigé en restant sur des hints de récence/âge sans garantie.
- état obtenu en fin de passe:
  - le cockpit peut maintenant montrer qu’un snapshot est récent, vieillissant, possiblement stale, ou non horodaté ;
  - l’opérateur dispose d’un petit garde-fou d’honnêteté sans nouvelle branche de workflow.
- prochaine faiblesse structurelle identifiée:
  - maintenant que l’âge du snapshot est visible, le prochain vrai besoin n’est pas plus de métriques, mais une éventuelle guidance bornée sur **quand** cette stale-truth justifie simplement de réouvrir le résumé courant en premier, sans créer un nouveau panneau.


## v238 — stale-first followup restraint, summary-reread nudge, and no-extra-cockpit-branch discipline
- version / date: v238 / 2026-04-24
- intention réelle: ajouter une très petite retenue de guidance quand le cockpit visible commence déjà à vieillir, pour éviter d’ouvrir trop vite un détail fin alors que le snapshot courant n’est peut-être plus très frais.
- hypothèse de travail: après v237, la vérité cockpit expose déjà l’âge du snapshot ; une couche supplémentaire très bornée peut simplement dire “relis d’abord le résumé courant” sans créer de nouvelle branche opérateur.
- état d’ancrage dans l’existant:
  - la distribution cockpit, le seam staged/commit/reread, le why-this-first, la stabilité du follow-up et la stale-truth visibility existent déjà ;
  - la passe ne doit pas ouvrir un nouveau panneau ni une nouvelle pseudo-vérification.
- fichiers touchés:
  - `branch_demo/cockpit_stale_first_followup_truth.py`
  - `branch_demo/engine.py`
  - `branch_demo_static/play-assets/play.js`
  - `tests/test_v238_stale_first_followup_restraint_summary_reread_nudge_and_no_extra_cockpit_branch_discipline.py`
  - `docs/jdr_stale_first_followup_restraint_summary_reread_nudge_and_no_extra_cockpit_branch_discipline_guide.md`
  - `docs/jdr_ai_runtime_orchestration_guide.md`
  - `docs/jdr_lab_notebook.md`
  - `v238_stale_first_followup_restraint_summary_reread_nudge_and_no_extra_cockpit_branch_discipline_pass_report.md`
- décisions prises:
  - nouvelle couche compacte `staleFirstFollowup` ;
  - nudge de relecture du résumé courant uniquement quand la stale-truth est déjà `aging`, `stale`, ou sans timestamp fiable ;
  - pas de changement de bloc détaillé ciblé ;
  - pas de nouvelle branche cockpit.
- refus explicites / choses non ajoutées:
  - pas de vérification automatique runtime ;
  - pas de nouveau panneau cockpit ;
  - pas de workflow en deux temps obligatoire ;
  - pas de fuite vers la table.
- tests exécutés et résultats:
  - `python -m py_compile branch_demo/cockpit_stale_first_followup_truth.py branch_demo/engine.py tests/test_v238_stale_first_followup_restraint_summary_reread_nudge_and_no_extra_cockpit_branch_discipline.py` → OK ;
  - `node --check branch_demo_static/play-assets/play.js` → OK ;
  - `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v238_stale_first_followup_restraint_summary_reread_nudge_and_no_extra_cockpit_branch_discipline.py` → `3 passed, 1 warning` ;
  - voisinage cockpit/régie v233–v237 → `20 passed, 1 warning`.
- régressions rencontrées et corrections:
  - aucune régression fonctionnelle ciblée ;
  - le point sensible était d’éviter de créer une nouvelle branche cockpit ; correction par simple injection d’un hint dans le bloc follow-up existant.
- état obtenu en fin de passe:
  - le cockpit sait maintenant nudger une relecture du résumé courant quand la vérité visible commence déjà à vieillir ;
  - cette retenue reste bornée et ne crée pas une nouvelle section à chasser ;
  - la table reste inchangée.
- prochaine faiblesse structurelle identifiée:
  - si on continue à ajouter des micro-guidances cockpit, la prochaine vraie question deviendra sans doute la consolidation ou l’arrêt de ces couches, pas l’ajout de nouvelles branches.

## v239 — table-first multiplayer dice policy and player join recovery

- version / date: v239 / 2026-05-01
- intention réelle: geler le poste de pilotage IA et recentrer la branche sur le produit réel : une table de JDR papier multijoueur où le MJ, les PNJ et éventuellement certains PJ peuvent être IA.
- décision produit: il n'y a pas plusieurs versions. Le multijoueur n'est pas une variante future : c'est la surface normale de table, même si l'implémentation reste encore locale/dev-first.
- état d'ancrage dans l'existant:
  - `/table` existe déjà comme portail joueur ;
  - les dés libres frontend existent déjà ;
  - les roll requests publiques existent déjà ;
  - le cockpit existe mais ne doit plus conduire les prochaines passes.
- fichiers touchés:
  - `branch_demo/engine.py`
  - `branch_demo_static/play-assets/table.js`
  - `branch_demo_static/play-assets/play.js`
  - `branch_demo_static/play-assets/play.css`
  - `tests/test_v239_table_first_multiplayer_dice_policy_and_join_recovery.py`
  - `docs/jdr_table_first_multiplayer_dice_policy_and_join_recovery_guide.md`
  - `docs/jdr_lab_notebook.md`
  - `v239_table_first_multiplayer_dice_policy_and_join_recovery_pass_report.md`
- décisions prises:
  - aucune nouvelle couche cockpit ;
  - un siège joueur n'est plus considéré joint seulement parce qu'un ancien `play_table_seat` existe en localStorage ;
  - ajout d'un `tableDicePolicy` runtime pour distinguer dés libres sans conséquence et dés demandés à conséquence ;
  - en présence d'un roll request MJ/IA public, les boutons de dés libres décoratifs sont bloqués côté `/table` ;
  - les dés à conséquence reçoivent une classe visuelle dédiée ;
  - les requêtes publiques sans actorId sont traitées comme ouvertes à la table : le premier joueur qui répond/roule les résout.
- refus explicites / choses non ajoutées:
  - pas de nouveau panneau cockpit ;
  - pas de nouvelle guidance cockpit ;
  - pas de prétention de sécurité multiplayer hébergée ;
  - pas de conversion des dés libres en résolution automatique.
- tests exécutés et résultats:
  - `node --check branch_demo_static/play-assets/table.js` → OK
  - `node --check branch_demo_static/play-assets/play.js` → OK
  - exécution manuelle des fonctions du test v239 avec `/usr/bin/python3` → OK
- validations non reproduites:
  - `pytest` indisponible sur `/usr/bin/python3`; `/opt/pyvenv/bin/python` pend dans ce conteneur ;
  - `py_compile branch_demo/engine.py` timeout à cause de la taille/du contexte ;
  - pas de boot backend ni de QA navigateur.
- état obtenu en fin de passe:
  - la table joueur devient plus robuste contre les sièges fantômes ;
  - les dés libres restent permis mais clairement sans conséquence ;
  - un jet demandé par le MJ/IA prend visuellement et fonctionnellement le dessus ;
  - le poste de pilotage reste gelé.
- prochaine faiblesse structurelle identifiée:
  - il faut maintenant faire un smoke réel de jonction `/table` + roll request + résolution visible, au lieu d'ajouter de nouveaux concepts.

## v240 — real multiplayer smoke, player alias, and server-side dice lock

- version / date: v240 / 2026-05-02
- intention réelle: passer d'une correction table-first à un chemin multijoueur concret, sans réouvrir le cockpit IA.
- décision produit: `/player` et `/table` sont des surfaces normales de joueur/table. `/play` reste l'espace hôte/préparation/opérateur. Le cockpit IA reste gelé et secondaire.
- état d'ancrage dans l'existant:
  - v239 avait clarifié dés libres vs dés demandés ;
  - le portail `/table` existait déjà ;
  - le problème restant était la jonction réelle joueur + la capacité à tester le chemin multijoueur sans navigateur.
- fichiers touchés:
  - `main.py`
  - `branch_demo/engine.py`
  - `branch_demo_static/table.html`
  - `branch_demo_static/play-assets/play.js`
  - `branch_demo_static/play-assets/table.js`
  - `qa/jdr_multiplayer_smoke_client.py`
  - `tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py`
  - `docs/jdr_real_multiplayer_smoke_player_alias_and_server_dice_lock_guide.md`
  - `docs/jdr_lab_notebook.md`
  - `v240_real_multiplayer_smoke_player_alias_and_server_dice_lock_pass_report.md`
- décisions prises:
  - ajout d'un alias `/player` vers le même client que `/table` ;
  - exposition de `playerUrl` / `playerUrlWithCode` dans `tablePortalAccess` ;
  - le résumé hôte affiche maintenant un lien joueur cliquable ;
  - `join_lobby_player` ne recherche plus le siège rejoint par nom affiché ; il génère et retourne directement un `seatId` unique ;
  - support de liens directs QA/demo avec `seatName`, `name`, `actorId`, `seatId`, `autoJoin=1` ;
  - ajout d'un garde serveur empêchant le partage de dés libres ordinaires quand un jet MJ/IA public à conséquence est en attente ;
  - ajout d'un client smoke HTTP stdlib pour tester deux joueurs et une demande de jet ouverte.
- refus explicites / choses non ajoutées:
  - pas de nouvelle surface cockpit ;
  - pas de sécurité multiplayer hébergée ;
  - pas de comptes joueurs ;
  - pas de transformation des dés libres en résolution automatique ;
  - pas de nouvelle version séparée du jeu.
- tests exécutés et résultats:
  - `node --check branch_demo_static/play-assets/table.js` → OK ;
  - `node --check branch_demo_static/play-assets/play.js` → OK ;
  - `/usr/bin/python3 -m py_compile qa/jdr_multiplayer_smoke_client.py tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py` → OK ;
  - `/usr/bin/python3 -m py_compile branch_demo/engine.py main.py branch_demo/router.py` → OK ;
  - exécution manuelle des fonctions du test v240 avec `/usr/bin/python3` → OK.
- validations non reproduites:
  - pas de `pytest` complet ;
  - pas de boot backend ;
  - pas de QA navigateur ;
  - le client smoke n'a pas été lancé contre un serveur réel dans ce conteneur.
- état obtenu en fin de passe:
  - un lien joueur explicite existe ;
  - deux joueurs peuvent être joints de façon plus déterministe côté API ;
  - la règle des dés libres bloqués pendant un jet à conséquence existe côté frontend et côté serveur ;
  - un smoke client permet de vérifier réellement le chemin HTTP local dès qu'un backend est lancé.
- prochaine faiblesse structurelle identifiée:
  - lancer le smoke client contre un backend réel, puis réparer les erreurs concrètes sur la couture action/roll/resolution/history/table sync.

## v241 — player-visible resolution truth and multiplayer smoke extension
- version / date: v241 / 2026-05-02
- intention réelle: arrêter l’extension cockpit et consolider la vérité visible côté joueurs après un jet demandé MJ/IA.
- hypothèse de travail: v240 rend la jonction multijoueur et le blocage des dés libres utilisables ; la faiblesse suivante est la lisibilité de la résolution une fois le premier joueur répondant passé.
- état d’ancrage dans l’existant:
  - `/player` et `/table` existent déjà comme surface joueur ;
  - les dés libres et les dés demandés sont déjà distingués ;
  - le cockpit reste gelé et secondaire.
- fichiers touchés:
  - `branch_demo/engine.py`
  - `branch_demo_static/table.html`
  - `branch_demo_static/play-assets/table.js`
  - `branch_demo_static/play-assets/play.css`
  - `qa/jdr_multiplayer_smoke_client.py`
  - `tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py`
  - `docs/jdr_player_visible_resolution_truth_and_multiplayer_smoke_extension_guide.md`
  - `docs/jdr_lab_notebook.md`
  - `v241_player_visible_resolution_truth_and_multiplayer_smoke_extension_pass_report.md`
- décisions prises:
  - ajout de `tableResolutionTruth` côté backend, exposé dans view et sync ;
  - ajout d’une carte joueur “Dernière résolution visible” ;
  - mutation table sync explicite pour `free_roll_candidate`, `manual_table_roll`, `roll_resolution` ;
  - extension du smoke client pour vérifier history / diceTray / sync / truth après jet demandé.
- refus explicites / choses non ajoutées:
  - pas de nouveau cockpit ;
  - pas de sécurité hosted multiplayer ;
  - pas de transformation des dés libres en dés mécaniques ;
  - pas de nouvelle version du jeu.
- tests exécutés et résultats:
  - `node --check branch_demo_static/play-assets/table.js` → OK
  - `node --check branch_demo_static/play-assets/play.js` → OK
  - `py_compile` sur engine/router/main/client smoke/tests v240-v241 → OK
  - `pytest -q tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py` → `4 passed`
  - `pytest -q tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py` → `9 passed`
  - backend live démarré sur `127.0.0.1:18473`, puis `python qa/jdr_multiplayer_smoke_client.py --base http://127.0.0.1:18473` → `status: ok`, `lastMutation.kind: roll_resolution`, `tableResolutionTruth.consequenceBearing: true`
- état obtenu en fin de passe:
  - un joueur peut lire explicitement si le dernier jet est décoratif ou pris en compte ;
  - la table sync reflète les événements de dés visibles ;
  - le smoke multijoueur vérifie désormais la couture request → roll → truth → history → tray.
- prochaine faiblesse structurelle identifiée:
  - tester et verrouiller le flux complet “déclaration joueur → demande de jet → résolution visible”, au-delà du jet demandé créé directement par endpoint.

## v242 — player visual shell, theme tokens, dice skins, and optional scene illustration hook
- version / date: v242 / 2026-05-03
- intention réelle: reconnaître que la surface joueur d’un JDR papier assisté doit porter une ambiance visuelle lisible, et pas seulement fonctionner comme une console de commande.
- hypothèse de travail: après v239-v241, le multijoueur et la vérité visible des dés sont assez solides pour ouvrir une première passe d’instanciation graphique, tant qu’elle reste simple, optionnelle et table-facing.
- état d’ancrage dans l’existant:
  - `/player` et `/table` sont déjà les surfaces normales des joueurs ;
  - les dés libres et les dés à conséquence sont déjà distingués ;
  - le cockpit IA reste gelé et secondaire.
- fichiers touchés:
  - `branch_demo/engine.py`
  - `branch_demo_static/table.html`
  - `branch_demo_static/play-assets/table.js`
  - `branch_demo_static/play-assets/play.css`
  - `tests/test_v242_player_visual_shell_theme_tokens_dice_skins_and_scene_illustration_hook.py`
  - `docs/jdr_player_visual_shell_theme_tokens_dice_skins_and_scene_illustration_hook_guide.md`
  - `docs/jdr_lab_notebook.md`
  - `v242_player_visual_shell_theme_tokens_dice_skins_and_scene_illustration_hook_pass_report.md`
- décisions prises:
  - ajout d’un sélecteur de thème joueur limité à trois thèmes initiaux : `obsidian`, `parchment`, `orbital` ;
  - ajout de tokens CSS player-only pour les surfaces, accents, fonts et dés ;
  - ajout de skins de dés thématiques sans modifier la vérité `die-free` / `die-consequence` ;
  - ajout d’un hook backend `sceneIllustrationDraftHook` prompt-only, sans génération image automatique ;
  - rendu frontend d’une carte optionnelle “Croquis de scène” avec placeholder et prompt copiable.
- refus explicites / choses non ajoutées:
  - pas de nouveau cockpit ;
  - pas de provider text-to-image ;
  - pas d’appel image automatique ;
  - pas de génération à chaque tour ;
  - pas de changement des règles de dés ou du multijoueur.
- tests exécutés et résultats:
  - `node --check branch_demo_static/play-assets/table.js` → OK ;
  - `node --check branch_demo_static/play-assets/play.js` → OK ;
  - `py_compile` sur `engine.py`, `main.py`, `router.py` et le test v242 → OK ;
  - `pytest -q tests/test_v242_player_visual_shell_theme_tokens_dice_skins_and_scene_illustration_hook.py` → `3 passed` ;
  - `pytest -q tests/test_v240_real_multiplayer_smoke_client_player_alias_and_dice_lock_server_guard.py tests/test_v241_player_visible_resolution_truth_and_multiplayer_smoke_extension.py tests/test_v242_player_visual_shell_theme_tokens_dice_skins_and_scene_illustration_hook.py` → `12 passed` ;
  - backend live sur `127.0.0.1:18474`, puis smoke client multijoueur réel → `status: ok`.
- état obtenu en fin de passe:
  - la surface joueur dispose d’une première vraie coque visuelle thémable ;
  - les dés deviennent des objets d’ambiance tout en conservant leur statut mécanique ;
  - une future IA text-to-image peut être branchée via un prompt de croquis sans devenir une dépendance du jeu.
- prochaine faiblesse structurelle identifiée:
  - faire une QA navigateur réelle des trois thèmes et ajuster lisibilité/layout avant d’ajouter plus d’ambiance.

## v243 — AI MJ provider wiring, join-token preservation, and setup truth
- version / date: v243 / 2026-05-03
- intention réelle: corriger la vérité de lancement de la table multijoueur avec MJ IA par défaut, sans rouvrir le poste de pilotage.
- décision produit: `/player` est la surface normale du joueur ; `/play` reste une surface de préparation/hôte ; le cockpit IA reste secondaire et gelé.
- problèmes visés:
  - le jeton de partie pouvait devenir introuvable après un handoff live parce que la redirection perdait `joinCode` ;
  - le catalogue provider JDR affichait des providers génériques non forcément branchés sur le chemin MJ IA réel ;
  - OpenAI natif n'était pas encore câblé dans `branch_demo.providers.call_chat_provider` ;
  - plusieurs options de création n'expliquaient pas clairement leur impact ludique.
- fichiers touchés:
  - `main.py`
  - `branch_demo/providers.py`
  - `branch_demo/content.py`
  - `branch_demo_static/play.html`
  - `branch_demo_static/play-assets/play.js`
  - `branch_demo_static/play-assets/play.css`
  - `tests/test_v243_ai_mj_provider_join_token_and_setup_truth.py`
  - `docs/jdr_ai_mj_provider_join_token_and_setup_truth_guide.md`
  - `v243_ai_mj_provider_join_token_and_setup_truth_pass_report.md`
- changements:
  - `/play?session=...` redirige maintenant vers `/player?session=...&joinCode=...` quand la session est déjà live ;
  - `handoffSessionToTable` conserve `playerUrlWithCode` au lieu de produire une URL nue ;
  - le catalogue provider JDR ne liste plus que les providers réellement câblés pour l'IA MJ ;
  - ajout du chemin OpenAI natif avec exigence explicite de `OPENAI_API_KEY` ;
  - ajout de `setup-truth-summary` et `provider-truth-summary` pour expliquer l'impact des choix de création.
- refus explicites:
  - pas de nouveau cockpit ;
  - pas de monitoring provider ;
  - pas de promesse de reachability ;
  - pas de multivers de modes de jeu : c'est toujours une seule table JDR papier assistée IA.
- validation:
  - syntaxe JS OK ;
  - py_compile ciblé OK ;
  - tests v240-v243: `15 passed` ;
  - smoke multijoueur HTTP réel contre backend local: `status: ok`, `playerUrlWithCode` contient le join code, mutation `roll_resolution`.
- prochaine faiblesse:
  - effectuer une QA navigateur réelle du lancement, du lien joueur et de la compréhension des options ; puis verrouiller le chemin déclaration joueur -> arbitrage MJ IA -> demande de jet -> réponse joueur -> résolution visible.

## v244 — launch gate provider validation, waiting-room lock, player-delegated choices, and Table Vivante identity
- version / date: v244 / 2026-05-05
- intention réelle: faire cesser l’ambiguïté du lancement : l’IA MJ doit être validée avant ouverture aux joueurs ; OpenAI n’est pas obligatoire ; le créateur lance puis ne garde pas les options de lancement sous la main.
- décisions prises:
  - ajout d’un endpoint `POST /api/play/provider/validate` ;
  - validation par réponse réelle du provider choisi, local ou API ;
  - token de validation exigé au bootstrap pour un MJ IA provider-backed ;
  - bouton `Créer la partie` verrouillé tant que provider/choix ne sont pas prêts ;
  - cases “choix par les joueurs” pour grandes catégories ;
  - salon d’attente avec chat ;
  - identité user-facing `Table Vivante` ;
  - pas de renommage du dossier technique `branch_demo` pour éviter une migration fragile.
- refus explicites / choses non ajoutées:
  - pas de cockpit supplémentaire ;
  - pas de dépendance obligatoire à OpenAI ;
  - pas de retour aux options de lancement après création ;
  - pas de claim de plateforme multijoueur production.
- validation:
  - py_compile ciblé OK ;
  - node --check sur `play.js` et `table.js` OK ;
  - tests v240-v244 : `20 passed` ;
  - backend local + smoke client HTTP : OK.
- prochaine faiblesse:
  - QA navigateur visuelle/ergonomique de la validation provider, salle d’attente, votes délégués et passage vers création de personnage/première scène.

## v245 — AI launch blocks, role fallback, embeddings, and player-choice delegation
- version / date: v245 / 2026-05-06
- intention réelle: reconstruire depuis l’archive v244 la passe demandée sur les blocs IA de lancement, avec un contrat backend réel plutôt qu’une simple décoration frontend.
- décisions prises:
  - le mode `MJ AI sans assistance humaine` affiche un bloc `Configuration IA du MJ` ;
  - l’IA principale a le rôle `all · MJ généraliste` par défaut ;
  - si le créateur choisit un rôle spécialisé pour l’IA principale, ce choix est transmis au backend ;
  - des IA secondaires peuvent être ajoutées avec provider, endpoint, API env, modèle, rôle, puissance estimée et hyperparamètres ;
  - les IA secondaires ont un bouton de test provider réel ;
  - un fichier backend dédié `branch_demo/ai_launch_plan.py` calcule les slots configurés/validés, les rôles explicites et les rôles repris par fallback ;
  - la règle de fallback retient la meilleure IA généraliste selon `API / haute capacité > local B élevé > local B moyen > local B faible > inconnu` ;
  - un bloc mémoire/embeddings déclare mode mémoire, provider, modèle, retrieval, top K et chunk size ;
  - une case permet de marquer la configuration IA comme discutée avec les joueurs.
- fichiers touchés:
  - `branch_demo/ai_launch_plan.py`
  - `branch_demo/router.py`
  - `branch_demo/engine.py`
  - `branch_demo/content.py`
  - `branch_demo_static/play.html`
  - `branch_demo_static/play-assets/play.js`
  - `branch_demo_static/play-assets/play.css`
  - `tests/test_v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice.py`
  - `docs/jdr_ai_launch_blocks_role_fallback_embeddings_and_player_choice_guide.md`
  - `v245_ai_launch_blocks_role_fallback_embeddings_and_player_choice_pass_report.md`
- refus explicites / limites:
  - pas de faux RAG complet : le bloc embeddings reste déclaratif et non bloquant ;
  - pas de vote joueur complet sur providers/modèles ;
  - pas de cockpit visible supplémentaire ;
  - pas de blocage de la partie si une IA spécialisée prévue manque.
- validation:
  - py_compile ciblé OK ;
  - `node --check` sur `play.js` et `table.js` OK ;
  - test v245: `6 passed` ;
  - tests v240-v245: `26 passed`.
- prochaine faiblesse:
  - QA navigateur réelle du corridor `provider validé → créer déverrouillé → génération verrouillée → salle d’attente → votes/chat → création personnage ou première scène`.

## v246 — Launch corridor host controls and staged-launch truth
- version / date: v246 / 2026-05-06
- intention réelle: compléter le corridor de lancement après les blocs IA v245, sans transformer la salle d’attente en cockpit technique.
- décisions prises:
  - ajout d’un bloc hôte `launch-room-corridor` dans la salle d’attente ;
  - affichage compact de la phase, des joueurs rejoints/en attente/prêts, des votes actifs et du chat ;
  - boutons hôte pour passer à `world_vote`, `rules_vote`, `character_build`, `ready_check` ou `in_play` ;
  - réutilisation de l’endpoint backend existant `/lobby/advance` ;
  - ajout d’un résumé backend `launchCorridor` dans `lobby` ;
  - correction importante : la case `Lobby avant scène` n’est plus ignorée par le payload frontend.
- fichiers touchés:
  - `branch_demo/engine.py`
  - `branch_demo_static/play.html`
  - `branch_demo_static/play-assets/play.js`
  - `branch_demo_static/play-assets/play.css`
  - `tests/test_v246_launch_corridor_host_controls_and_staged_launch_truth.py`
  - `docs/jdr_launch_corridor_host_controls_and_staged_launch_truth_guide.md`
  - `v246_launch_corridor_host_controls_and_staged_launch_truth_pass_report.md`
- refus explicites / limites:
  - pas de QA navigateur complète ;
  - pas de vote provider/modèle complet côté joueurs ;
  - pas de monitoring LLM ;
  - pas de RAG complet derrière le bloc embeddings.
- validation:
  - py_compile ciblé OK ;
  - `node --check branch_demo_static/play-assets/play.js` → OK ;
  - `node --check branch_demo_static/play-assets/table.js` → OK ;
  - test v246: `3 passed` ;
  - tests v240-v246: `29 passed`.
- prochaine faiblesse:
  - effectuer une vraie QA navigateur du corridor hôte + portail joueur : provider vert, création, salle d’attente, votes, chat, phase personnage, handoff `/player`.

## v247 — Game loop creation, turns, scene end, and wiring smoke
- version / date: v247 / 2026-05-06
- intention réelle: simuler une vraie boucle de jeu après les passes v245-v246 afin de vérifier les branchements concrets plutôt que seulement les morceaux de surface.
- décisions prises:
  - ajout d’un test end-to-end via FastAPI `TestClient` ;
  - ajout d’un smoke client HTTP stdlib exécutable contre un backend lancé ;
  - la boucle vérifie création, lobby, joueurs, chat, votes, ready, handoff `/play` vers `/player`, actions, réaction/pending-roll éventuels, résolution de scène et sauvegarde ;
  - le test utilise un provider local stub sans modèle pour ne déclencher aucun appel API/LLM externe ;
  - la “fin” validée est une fin de scène (`resolved`) suivie d’une sauvegarde, pas encore un système d’épilogue de campagne.
- fichiers touchés:
  - `tests/test_v247_game_loop_creation_turns_end_and_wiring.py`
  - `qa/jdr_game_loop_smoke_client.py`
  - `docs/jdr_game_loop_creation_turns_end_and_wiring_guide.md`
  - `v247_game_loop_creation_turns_end_and_wiring_pass_report.md`
  - `docs/jdr_lab_notebook.md`
- refus explicites / limites:
  - pas de QA navigateur Playwright ;
  - pas de nouvel endpoint d’épilogue ;
  - pas de durcissement multijoueur production ;
  - pas d’appel LLM externe dans la boucle de test.
- validation:
  - py_compile ciblé OK ;
  - `node --check` sur `play.js` et `table.js` OK ;
  - test v247: `1 passed` ;
  - tests ciblés v240-v247: `30 passed`.
- prochaine faiblesse:
  - exécuter une QA navigateur visuelle du corridor complet ou implanter une surface explicite de fin/épilogue si l’on veut distinguer fin de scène, fin de session, et fin de campagne.

## v249 — Poor embedding summary/grep fallback
- version / date: v249 / 2026-05-07
- intention réelle: garantir que la mémoire reste exploitable même sans embeddings, sans mentir sur l’existence d’un vector store ou d’un provider fonctionnel.
- décisions prises:
  - ajout d’un contrat `memoryRuntime` explicite avec `activeBackend = poor_embedding_summary_grep_v1` ;
  - le backend vectoriel est explicitement déclaré `vector_adapter_not_configured` ;
  - chaque chunk ingéré reçoit un résumé pauvre, une catégorie, des mots-clés de grep et des métadonnées d’adapter honnêtes ;
  - `chunkSize` issu du lancement gouverne maintenant l’ingestion mémoire ;
  - la recherche expose `fallbackSummary`, `fallbackCategory`, `grepMatches`, `retrieval` et `fallbackIndex` ;
  - la salle de lancement et le Memory Studio affichent le backend mémoire et le fallback résumé+grep.
- fichiers touchés:
  - `branch_demo/memory_cluster.py`
  - `branch_demo/engine.py`
  - `branch_demo_static/play-assets/play.js`
  - `branch_demo_static/play-assets/memory-studio.js`
  - `tests/test_v249_poor_embedding_summary_grep_fallback.py`
  - `docs/jdr_poor_embedding_summary_grep_fallback_guide.md`
  - `docs/jdr_memory_connector_roadbook.md`
  - `v249_poor_embedding_summary_grep_fallback_pass_report.md`
- refus explicites / limites:
  - pas de faux embeddings ;
  - pas de base vectorielle ;
  - pas d’appel provider embeddings externe ;
  - pas de reranking sémantique ;
  - pas de QA navigateur Playwright.
- validation:
  - py_compile ciblé OK ;
  - `node --check` sur `play.js`, `table.js`, `memory-studio.js` OK ;
  - test v249: `2 passed` ;
  - tests v245+v246+v249: `11 passed` ;
  - test v247: `1 passed`.
- prochaine faiblesse:
  - raccorder plus tard un vrai adapter embeddings/vector store, mais seulement avec un contrat de disponibilité clair et sans rendre le fallback pauvre dépendant de lui.

## v250 — Provider stability, visible party code, and launch ambience rail
- version / date: v250 / 2026-05-08
- intention réelle: rendre le corridor de lancement moins capricieux côté provider, rendre le code de partie impossible à manquer, et donner aux joueurs une salle d’attente plus incarnée avant la première scène.
- décisions prises:
  - la validation provider réussie est persistée côté navigateur en `sessionStorage`, indexée par l’empreinte exacte `provider|model|baseUrl|apiKeyEnv` ;
  - au retour arrière, le badge vert est restauré seulement si l’empreinte est inchangée ;
  - le backend reste souverain : si son token mémoire a disparu après redémarrage, il refuse encore le lancement et impose une revalidation ;
  - `lobby` expose désormais directement `joinCode` et `managerCode` ;
  - `launchCorridor` passe à `launch_corridor_v2` et expose `partyCode`, `progressTheme`, `progressSteps`, `activeProgressStep`, `launchCountdown` et `providerDiagnostics` ;
  - la salle d’attente hôte affiche un grand bloc “Code de partie”, des liens copiables, une barre de progression interactive et un compte à rebours avant la première scène ;
  - les intitulés de progression sont thématiques, mais explicitement non assimilés à une télémétrie modèle.
- fichiers touchés:
  - `branch_demo/engine.py`
  - `branch_demo_static/play.html`
  - `branch_demo_static/play-assets/play.js`
  - `branch_demo_static/play-assets/play.css`
  - `tests/test_v250_provider_stability_party_code_and_launch_ambience.py`
  - `docs/jdr_provider_stability_party_code_and_launch_ambience_guide.md`
  - `v250_provider_stability_party_code_and_launch_ambience_pass_report.md`
  - `docs/jdr_lab_notebook.md`
- refus explicites / limites:
  - pas de faux monitoring provider ;
  - pas de promesse que le token navigateur reste valide après redémarrage backend ;
  - pas de QA navigateur Playwright ;
  - pas de génération asynchrone réelle derrière la barre d’ambiance.
- validation:
  - py_compile ciblé OK ;
  - `node --check` sur `play.js` et `table.js` OK ;
  - test v250: `2 passed`.
- prochaine faiblesse:
  - faire une vraie QA navigateur visuelle pour vérifier le clic retour arrière, le maintien du badge vert, la copie du code de partie, le countdown et la bascule vers `/player`/`/table`.

## v251 — Real launch preparation progress instead of decorative-only ambience
- version / date: v251 / 2026-05-12
- intention réelle: faire correspondre la barre de salle d’attente à ce qui est déjà généré, validé ou encore bloquant, sans mentir sur une télémétrie LLM inexistante.
- décisions prises:
  - garder `launch_corridor_v2` pour compatibilité avec les tests et surfaces v250 ;
  - ajouter `progressTruth.version = launch_preparation_truth_v1` comme nouveau contrat sémantique ;
  - remplacer la progression strictement phase-based par une liste de tâches runtime : provider, monde, règles, plan scénario, distribution/PNJ, mémoire, ouverture, votes, joueurs, ready-check, handoff ;
  - chaque tâche expose `kind`, `status`, `blocksOpening`, `facts` et `remainingDetail` ;
  - la barre calcule son pourcentage à partir des tâches `done/skipped/active`, non à partir d’un pourcentage décoratif ;
  - les libellés d’ambiance restent présents mais comme couche d’habillage, pas comme source de vérité ;
  - le frontend affiche les compteurs “tâches terminées”, “générations restantes” et “blocages avant scène”, puis une liste de ce qu’il reste à finir.
- fichiers touchés:
  - `branch_demo/engine.py`
  - `branch_demo_static/play-assets/play.js`
  - `branch_demo_static/play-assets/play.css`
  - `tests/test_v251_launch_progress_real_generation_truth.py`
  - `docs/jdr_real_launch_preparation_progress_guide.md`
  - `v251_real_launch_preparation_progress_pass_report.md`
  - `docs/jdr_lab_notebook.md`
- refus explicites / limites:
  - pas de fausse file async de génération ;
  - pas de faux streaming provider ;
  - pas de QA navigateur Playwright ;
  - la majorité de la génération reste synchrone au bootstrap, ce que la nouvelle barre rend visible.
- validation:
  - py_compile ciblé OK ;
  - `node --check` sur `play.js`, `table.js`, `memory-studio.js` OK ;
  - tests v245 + v246 + v247 + v249 + v250 + v251 : `16 passed`.
- prochaine faiblesse:
  - raccorder plus tard une vraie queue de génération asynchrone au même contrat `progressTruth`, si on décide d’autoriser une préparation longue observable depuis la salle d’attente.

## v252 — Async preparation worker and non-player-driven launch progress
- version / date: v252 / 2026-05-13
- intention réelle: faire en sorte que la préparation sous le capot avance côté serveur, sans dépendre uniquement des mouvements joueurs ou des clics de phase hôte.
- décisions prises:
  - ajouter `state.asyncPreparation` comme contrat de préparation serveur avec tâches, dépendances, statuts, progression, timestamps et événements ;
  - créer un worker daemon léger lancé après création d’une session staged ;
  - ajouter un tick serveur sûr à la lecture lobby/session pour que la progression avance même si le worker n’a pas encore tourné ou après reprise ;
  - exposer `lobby.launchCorridor.asyncPreparation` comme résumé compact ;
  - conserver `progressTruth.version = launch_preparation_truth_v1` pour compatibilité, en ajoutant un overlay async ;
  - distinguer `activeProgressStep` côté phase/lobby et `activeAsyncProgressStep` côté génération serveur ;
  - bloquer le passage `in_play` tant que des tâches async bloquantes restent en cours ;
  - auto-refresh côté launch room tant que la préparation n’est pas terminée ;
  - ajouter `asyncPreparationSpeed` pour tests et profils de préparation (`instant`, `test`, `fast`, `visible`, `slow`).
- fichiers touchés:
  - `branch_demo/engine.py`
  - `branch_demo/router.py`
  - `branch_demo_static/play-assets/play.js`
  - `branch_demo_static/play-assets/play.css`
  - `tests/test_v247_game_loop_creation_turns_end_and_wiring.py`
  - `tests/test_v251_launch_progress_real_generation_truth.py`
  - `tests/test_v252_async_preparation_launch_worker.py`
  - `docs/jdr_async_preparation_worker_guide.md`
  - `v252_async_preparation_worker_pass_report.md`
  - `docs/jdr_lab_notebook.md`
- refus explicites / limites:
  - pas de fausse télémétrie token LLM ;
  - pas encore de vraie queue distribuée ;
  - pas encore de provider long-running réellement branché ;
  - pas de QA navigateur Playwright.
- validation:
  - py_compile ciblé OK ;
  - `node --check` sur `play.js`, `table.js`, `memory-studio.js` OK ;
  - tests v245 + v246 + v247 + v249 + v250 + v251 + v252 : `18 passed`.
- prochaine faiblesse:
  - brancher progressivement de vrais jobs sur cette tuyauterie async : génération longue de monde, polissage scénario, indexation mémoire réelle, puis vraie télémétrie de disponibilité provider sans faux-semblant.

## v253 — Async preparation connector consolidation
- version / date: v253 / 2026-05-13
- intention réelle: consolider le worker asynchrone v252 pour qu’il devienne une couche de branchement explicite, et pas seulement un minuteur de progression.
- décisions prises:
  - ajouter un connecteur par tâche async (`target`, `kind`, `nextBinding`, `bindingStatus`) ;
  - ajouter `state.preparationArtifacts` pour enregistrer les effets/checkpoints idempotents appliqués à la complétion des tâches ;
  - faire appliquer des effets sûrs aux tâches terminées : monde, règles, plan scénario, distribution/PNJ, mémoire, ouverture ;
  - faire réellement exercer le backend mémoire courant par `memory_seed`, en remplissant `lastMemoryContext` avant ouverture ;
  - exposer `preparationBranching` dans le corridor de lancement ;
  - afficher côté launch room une ligne de vérité sur les branchements appliqués, le provider et le backend mémoire.
- fichiers touchés:
  - `branch_demo/engine.py`
  - `branch_demo_static/play-assets/play.js`
  - `tests/test_v253_async_preparation_connector_consolidation.py`
  - `docs/jdr_async_preparation_connector_consolidation_guide.md`
  - `v253_async_preparation_connector_consolidation_pass_report.md`
  - `docs/jdr_lab_notebook.md`
- refus explicites / limites:
  - pas encore d’appel provider de génération dans les tâches async ;
  - pas encore d’appel embeddings/vector store réel ;
  - pas de fausse télémétrie token/provider ;
  - pas de QA navigateur Playwright.
- validation:
  - py_compile ciblé OK ;
  - `node --check` sur `play.js`, `table.js`, `memory-studio.js` OK ;
  - tests v249 + v250 + v251 + v252 + v253 : `10 passed`.
- prochaine faiblesse:
  - attaquer un premier branchement réel, probablement `scenario_plan` vers un appel provider borné avec fallback déterministe vers le plan compilé existant.

## v254 — Provider recovery first scenario plan
- version / date: v254 / 2026-05-13
- intention réelle: corriger la doctrine de branchement provider : si le provider attendu s’emmêle pendant `scenario_plan`, la partie peut se suspendre ; la priorité est de pouvoir récupérer en branchant un provider plus à l’aise, pas de masquer l’échec par un fallback scénario silencieux.
- décisions prises:
  - brancher réellement `scenario_plan` sur un appel provider borné et JSON-only lorsque le lancement exige un provider IA validé ;
  - conserver le plan local compilé comme seed interne, mais ne pas l’utiliser comme “tout va bien” si le provider explicitement requis échoue ;
  - introduire `failed_recoverable` pour la tâche `scenario_plan` ;
  - exposer `state.providerRecovery` et `launchCorridor.providerRecovery` ;
  - bloquer l’ouverture de la première scène tant qu’une tâche provider bloquante est en échec récupérable ;
  - ajouter `POST /api/play/sessions/{session_id}/provider/recover` pour brancher un nouveau provider, sonder sa disponibilité, reconfigurer le runtime et relancer `scenario_plan`, `memory_seed`, `opening_frame` ;
  - ajouter une carte UI “Dépannage provider” dans la salle d’attente.
- fichiers touchés:
  - `branch_demo/engine.py`
  - `branch_demo/router.py`
  - `branch_demo_static/play.html`
  - `branch_demo_static/play-assets/play.js`
  - `branch_demo_static/play-assets/play.css`
  - `tests/test_v254_provider_recovery_first_scenario_plan.py`
  - `docs/jdr_provider_recovery_first_scenario_plan_guide.md`
  - `v254_provider_recovery_first_scenario_plan_pass_report.md`
  - `docs/jdr_lab_notebook.md`
- refus explicites / limites:
  - pas de “jeu indestructible” façon AAA ;
  - pas de fallback scénario silencieux quand le provider requis échoue ;
  - pas encore de streaming ni de télémétrie token ;
  - pas encore de branchement provider réel pour `npc_and_cast` et `opening_frame` ;
  - pas de QA navigateur Playwright.
- validation:
  - py_compile ciblé OK ;
  - `node --check` sur `play.js`, `table.js`, `memory-studio.js` OK ;
  - tests v245 + v246 + v247 + v249 + v250 + v251 + v252 + v253 + v254 : `22 passed`.
- prochaine faiblesse:
  - brancher ensuite `opening_frame` ou `npc_and_cast` sur le même modèle recovery-first, en évitant les faux fallback silencieux.

## v255 — Provider budgets, NPC/cast branch, opening branch
- version / date: v255 / 2026-05-13
- intention réelle: continuer les branchements provider sans masquer les échecs, en tenant compte des modèles locaux qui peuvent nécessiter un délai raisonnable pendant la préparation avant partie.
- décisions prises:
  - ajouter des budgets explicites `timeoutSeconds` + `maxTokens` aux appels provider de préparation ;
  - donner aux providers locaux / OpenAI-compatible des délais plus longs que les providers cloud : `scenario_plan` 180s, `npc_and_cast` 150s, `opening_frame` 150s par défaut ;
  - conserver un échec `blocked_recoverable` si le provider dépasse le budget ou renvoie une sortie invalide ;
  - brancher `npc_and_cast` sur le rôle `npc_director` avec enrichissement JSON court des PNJ existants ;
  - brancher `opening_frame` sur le rôle `gm_presenter` avec cadrage JSON court de première scène ;
  - faire réinitialiser par la récupération provider les tâches dépendantes `scenario_plan`, `npc_and_cast`, `memory_seed`, `opening_frame` ;
  - afficher côté launch room le budget du dernier appel et les budgets par connecteur.
- fichiers touchés:
  - `branch_demo/providers.py`
  - `branch_demo/engine.py`
  - `branch_demo/router.py`
  - `branch_demo_static/play-assets/play.js`
  - `tests/test_v254_provider_recovery_first_scenario_plan.py`
  - `tests/test_v255_provider_budgets_npc_opening_branching.py`
  - `docs/jdr_provider_budgets_npc_opening_branching_guide.md`
  - `v255_provider_budgets_npc_opening_branching_pass_report.md`
  - `docs/jdr_lab_notebook.md`
- refus explicites / limites:
  - pas de fallback scénario silencieux si un provider requis échoue ;
  - pas de streaming ni de télémétrie token ;
  - pas de queue distribuée ;
  - pas encore de génération provider du monde complet ;
  - pas de QA navigateur Playwright.
- validation:
  - py_compile ciblé OK ;
  - `node --check` sur `play.js`, `table.js`, `memory-studio.js` OK ;
  - tests v245 + v246 + v247 + v249 + v250 + v251 + v252 + v253 + v254 + v255 : `24 passed`.
- prochaine faiblesse:
  - attaquer le branchement provider de `world_context` ou ajouter une vraie UI de choix de budget/timeout par profil local/API avant lancement.

## v256 — Provider streaming preparation contract
- version / date: v256 / 2026-05-13
- intention réelle: préparer le branchement streaming des appels provider de préparation sans transformer le streaming en fallback ni masquer les échecs provider.
- décisions prises:
  - ajouter un adapter `call_chat_provider_stream(...)` pour Ollama, OpenAI et endpoints OpenAI-compatible ;
  - créer `state.preparationStream` comme journal borné des événements provider ;
  - exposer un endpoint SSE `/api/play/sessions/{session_id}/preparation/stream` ;
  - afficher une carte `Flux provider préparation` dans la salle d’attente ;
  - laisser le mode par défaut en `observe` pour ne pas imposer encore le streaming à tous les setups locaux ;
  - permettre l’activation explicite par `providerStreamingMode = enabled` ou `auto` ;
  - conserver `blocked_recoverable` si le provider échoue réellement ;
  - autoriser seulement un fallback sync si le handshake stream casse avant tout token.
- fichiers touchés:
  - `branch_demo/providers.py`
  - `branch_demo/engine.py`
  - `branch_demo/router.py`
  - `branch_demo_static/play.html`
  - `branch_demo_static/play-assets/play.js`
  - `branch_demo_static/play-assets/play.css`
  - `tests/test_v256_provider_streaming_preparation_contract.py`
  - `docs/jdr_provider_streaming_preparation_contract_guide.md`
  - `v256_provider_streaming_preparation_contract_pass_report.md`
  - `docs/jdr_lab_notebook.md`
- refus explicites / limites:
  - pas de fallback scénario silencieux ;
  - pas encore de streaming des tours de jeu ;
  - pas encore de toggle UI complet pour choisir le mode streaming ;
  - pas de queue distribuée ;
  - pas de QA navigateur Playwright.
- validation:
  - py_compile ciblé OK ;
  - `node --check` sur `play.js`, `table.js`, `memory-studio.js` OK ;
  - tests v245 + v246 + v247 + v249 + v250 + v251 + v252 + v253 + v254 + v255 + v256 : `26 passed`.
- prochaine faiblesse:
  - rendre le choix streaming visible au lancement (`observe / auto / enabled / disabled`) et tester contre un vrai provider local Ollama/LM Studio.

## v257 — Provider streaming exposed and table transition

- Exposed provider streaming as a first-class launch setup option instead of a hidden backend field.
- Added bootstrap payload field `providerStreamingMode` from the UI.
- Added `launchCorridor.providerStreaming` so the waiting room can state the chosen mode, enabled tasks, stream status, SSE backend and transition target.
- Kept the recovery-first doctrine: streaming observes/emits provider progress, but provider failure remains a recoverable block before table opening.
- Made the launch-room stream card visible before the first token when `auto` or `enabled` is selected.
- Added a compact localStorage handoff `play_table_launch_transition` so the player portal can display a small transition card after the first-scene handoff.
- Validation: py_compile, node checks, and targeted tests v245-v257 passed (`28 passed`).


## v258 — Backend-only install repair and real player table handoff

- version / date: v258 / 2026-05-14
- intention réelle: corriger les deux régressions signalées en test réel utilisateur: installateur JDR repartant sur npm/Vite malgré le mode backend-only, et transition de fin de préparation menant vers l’alias joueur au lieu d’une vraie table lisible.
- décisions prises:
  - faire de `--surface-mode jdr` / `-SurfaceMode jdr` un mode d’installation backend-only strict: Python requirements + DB, sans npm, sans Vite ;
  - conserver l’installation frontend uniquement en `editor` explicite ;
  - transmettre le surface mode depuis le manager graphique vers l’installateur ;
  - préférer Python 3.12/3.11 quand disponible et avertir si l’environnement force Python 3.13/3.14 ;
  - augmenter le délai de readiness backend par défaut à 90s ;
  - libérer les ports stale au lancement par défaut et afficher la fin du log backend si la readiness échoue ;
  - rediriger `/play?session=...` vers `/table?session=...` après ouverture de la partie ;
  - rendre `/table` visible même sans siège joueur déjà lié, en lecture/spectateur, tout en gardant l’envoi de déclaration réservé à un siège/acteur ;
  - élargir la table joueur en phase live pour que le cadre de scène, le transcript, les dés et la déclaration libre deviennent la surface principale.
- fichiers touchés:
  - `qa/linux/Install-LangSuite.sh`
  - `qa/linux/Launch-LangSuite.sh`
  - `qa/linux/README.md`
  - `qa/windows/Install-LangSuite.ps1`
  - `qa/windows/Launch-LangSuite.ps1`
  - `qa/windows/README.md`
  - `qa/launcher_core.py`
  - `main.py`
  - `branch_demo_static/play-assets/play.js`
  - `branch_demo_static/play-assets/table.js`
  - `branch_demo_static/play-assets/play.css`
  - `branch_demo_static/table.html`
  - `tests/test_v247_game_loop_creation_turns_end_and_wiring.py`
  - `tests/test_v258_jdr_backend_only_install_launcher_and_table_transition.py`
- refus explicites / limites:
  - pas encore de QA navigateur Playwright ;
  - pas encore de refonte complète de la table joueur ; cette passe corrige le handoff, le mode spectateur et l’espace visible ;
  - pas encore de diagnostic automatique fin sur les installations Python 3.14 déjà créées si aucune version 3.12/3.11 n’est disponible.
- validation:
  - `bash -n` sur les scripts Linux touchés OK ;
  - dry-run install JDR vérifié: pas de npm/Vite ;
  - dry-run install editor vérifié: npm/Vite conservé ;
  - py_compile ciblé OK ;
  - `node --check` sur `play.js`, `table.js`, `memory-studio.js` OK ;
  - tests v245 + v246 + v247 + v249 + v250 + v251 + v252 + v253 + v254 + v255 + v256 + v257 + v258 : `32 passed`.
- prochaine faiblesse:
  - refaire vraiment la table joueur comme surface principale de jeu, puis brancher le streaming live des tours côté table sans dépendre du cockpit.

## v259 — Turn loop player-table conductor

- version / date: v259 / 2026-05-14
- Goal: continue the live game logic after the repaired `/table` handoff by making the current turn loop visible and operable from the player table.
- Added a backend `turnLoop` frame exposed through `/view` and `/sync`.
- Added explicit turn skip route: `POST /api/play/sessions/{session_id}/turn/skip`.
- `/table` now shows a **Tour de jeu** card with active actor, required next step, turn order, AI/NPC advance, skip turn, and skip reaction controls.
- The controls are disabled unless the backend says the operation is valid.
- This remains paper-first: out-of-turn table speech is not forbidden, but mechanical ownership is now explicit.
- Files touched:
  - `branch_demo/engine.py`
  - `branch_demo/router.py`
  - `branch_demo_static/table.html`
  - `branch_demo_static/play-assets/table.js`
  - `branch_demo_static/play-assets/play.css`
  - `docs/jdr_turn_loop_player_table_conductor_guide.md`
  - `v259_turn_loop_player_table_conductor_pass_report.md`
  - `tests/test_v259_turn_loop_player_table_conductor.py`
- Validation:
  - py_compile OK
  - node checks OK
  - targeted tests v247 + v258 + v259: `7 passed`.

## v260 — Living conversation reaction loop

- version / date: v260 / 2026-05-14
- Goal: make discussion continue after player speech instead of only logging a declaration and waiting for the next mechanical input.
- Added `conversationLoop` as a live runtime seam for non-mechanical speech.
- Non-mechanical roleplay utterances now append a GM reaction and, when applicable, a PNJ/PJ IA response.
- The conversation beat does not spend action/reaction budgets and preserves the current turn owner.
- Added provider-aware generation via the existing role fault-containment path for `gm_presenter`, `npc_director`, and `companion_director`.
- Added deterministic fallback lines for local QA or missing provider cases, without treating them as final narrative quality.
- Added `POST /api/play/sessions/{session_id}/conversation/continue` for manual MJ/PNJ continuation from the table.
- Exposed conversation state in `/view`, `/sync`, and `turnLoop.conversationLoop`.
- `/table` now includes a **Faire répondre MJ/PNJ** button and displays the latest conversational beat in the turn card.
- Files touched:
  - `branch_demo/engine.py`
  - `branch_demo/router.py`
  - `branch_demo_static/table.html`
  - `branch_demo_static/play-assets/table.js`
  - `branch_demo_static/play-assets/play.css`
  - `docs/jdr_living_conversation_reaction_loop_guide.md`
  - `v260_living_conversation_reaction_loop_pass_report.md`
  - `tests/test_v260_living_conversation_reaction_loop.py`
- Validation:
  - py_compile OK
  - node checks OK
  - targeted tests v245-v260: `37 passed`.
- Next weakness:
  - stream live GM/PNJ conversation output during turns, and decide which live-play provider failures should suspend/recover rather than fallback.

## v261 — Spontaneous MJ reply after message submit

- version / date: v261 / 2026-05-14
- Goal: make the MJ answer directly after a player or AI player sends an in-scene message, instead of relying on a separate continuation button.
- Added `message_content_signals_v1` to classify each submitted line by direct address, question, quoted speech, social pressure, and concrete action.
- Added `message_submit_reaction_v1`, exposed as `state.lastMessageSubmitReaction`, `lastResolution.spontaneousReply`, `/view`, and `/sync`.
- Changed automatic conversation beats from generic `utterance` to explicit `message_submit`.
- Roleplay speech can now route to `gm_then_responder` or `gm_scene_reaction`.
- Mechanical actions route to `event_consequence`, keeping the existing action-resolution MJ response but making it visible as the spontaneous response to the submitted intervention.
- Social/information attempts that require arbitration route to `roll_gated_mj_arbitration`, so the MJ reacts by holding the answer instead of inventing a premature PNJ disclosure.
- `/conversation/continue` remains available as a manual continuation control, but it is no longer the normal path for responding to a sent message.
- Files touched:
  - `branch_demo/engine.py`
  - `branch_demo_static/play-assets/table.js`
  - `docs/jdr_spontaneous_mj_reply_after_message_submit_guide.md`
  - `v261_spontaneous_mj_reply_after_message_submit_pass_report.md`
  - `tests/test_v261_spontaneous_mj_reply_after_message_submit.py`
- Validation:
  - py_compile OK
  - node checks OK
  - targeted tests v245-v261: `40 passed`.
- Next weakness:
  - stream the MJ/PNJ/PJ IA response during live turns, and decide which live-turn provider failures should pause/recover instead of falling back.

## v262 — Table régie details collapsed by default

- version / date: v262 / 2026-05-14
- Goal: preserve table ambiance by hiding runtime/automatic-reply labels from the default player-facing turn card.
- Replaced the inline technical conversation line with a narrative reply card showing only MJ and optional PNJ/PJ IA text.
- Added a collapsed `Afficher la régie technique` details block for expected next step, blocking state, turn hint, response route, trigger, and auto marker.
- Softened the turn-loop helper copy in `table.html` so it reads as table rhythm support rather than an internal conductor/debug surface.
- Files touched:
  - `branch_demo_static/table.html`
  - `branch_demo_static/play-assets/table.js`
  - `branch_demo_static/play-assets/play.css`
  - `docs/jdr_table_regie_details_collapsed_guide.md`
  - `v262_table_regie_details_collapsed_pass_report.md`
  - `tests/test_v262_table_regie_details_collapsed.py`
- Validation:
  - py_compile OK
  - node checks OK
  - v259-v262 tests: `10 passed`
  - v245-v262 targeted current corridor tests: `42 passed`
- Note:
  - old v243/v244 tests still encode pre-v258 handoff/title assumptions and are intentionally not treated as current truth for this pass.
- Next weakness:
  - define a broader “ambiance vs régie” display policy for other table cards, especially resolution truth and provider activity.

## v263 — Launcher root import repair and live table spectator handoff

- version / date: v263 / 2026-05-15
- Trigger: real Linux run failed with `ModuleNotFoundError: No module named 'main'` during launcher preflight import from `qa/linux`; GUI launch also failed opaquely when the active Python lacked `_tkinter`; `/table` still felt like a small vignette after handoff instead of the main player table.
- Fixed `qa/linux/Launch-LangSuite.sh` so the backend import preflight runs inside `$PROJECT_ROOT`, matching the uvicorn working directory.
- Added `launch_headless_help()` in `qa/launcher_core.py`: when Tkinter is unavailable, the launcher prints direct backend-only JDR terminal commands instead of a traceback.
- Changed `/table` live rendering: phase `in_play` now shows the game table even if the visitor has not claimed a seat. Unjoined live visitors are explicit read-only/spectator users until they open the join panel.
- Rebalanced the live table layout so the play surface dominates and join/status/regie panels sit to the side.
- Replaced stale `/player` handoff copy in `play.js` with `/table` language.
- Files touched:
  - `qa/linux/Launch-LangSuite.sh`
  - `qa/launcher_core.py`
  - `branch_demo_static/play-assets/table.js`
  - `branch_demo_static/play-assets/play.css`
  - `branch_demo_static/play-assets/play.js`
  - `docs/jdr_launcher_root_and_live_table_spectator_repair_guide.md`
  - `v263_launcher_root_and_live_table_spectator_repair_pass_report.md`
  - `tests/test_v263_launcher_root_and_live_table_spectator.py`
- Validation:
  - shell syntax OK
  - py_compile OK
  - node checks OK
  - targeted launcher/table tests OK
- Next weakness:
  - run a real browser corridor test and continue live table conversation/provider streaming once the launcher is stable on the user's machine.

## v264 — Root launcher wrappers and conversation momentum

- version / date: v264 / 2026-05-15
- Trigger: the QA launcher path had been repaired, but root-level launching still remained awkward or dependent on the GUI/Tkinter path. The live table also needed a player-facing next-beat cue after MJ/PNJ responses, without exposing technical labels.
- Added root wrappers:
  - `Install-LangSuite.sh`
  - `Launch-LangSuite.sh`
  - `Stop-LangSuite.sh`
- Changed `LangSuiteLauncher.sh` so its default Linux shell behavior launches backend-only JDR mode; GUI manager remains opt-in with `--gui` / `--manager`.
- Added `conversation_momentum_v1` in the engine to summarize what naturally comes after a spontaneous MJ/PNJ/PJ IA response.
- Exposed conversation momentum through `conversationLoop`, `lastBeat`, and `turnLoop`.
- Table UI now shows an ambient **Suite naturelle** block with suggested moves while keeping runtime labels in the collapsed régie details.
- Files touched:
  - `LangSuiteLauncher.sh`
  - `Launch-LangSuite.sh`
  - `Install-LangSuite.sh`
  - `Stop-LangSuite.sh`
  - `branch_demo/engine.py`
  - `branch_demo_static/play-assets/table.js`
  - `branch_demo_static/play-assets/play.css`
  - `docs/jdr_root_launcher_wrappers_and_conversation_momentum_guide.md`
  - `v264_root_launcher_wrappers_and_conversation_momentum_pass_report.md`
  - `tests/test_v264_root_launcher_wrappers_and_conversation_momentum.py`
- Validation:
  - shell syntax OK
  - py_compile OK
  - node check OK
  - v245-v264 targeted tests: `50 passed`
- Next weakness:
  - add a browser-level corridor smoke test, then branch live turn streaming rather than only preparation streaming.

## v265 — Launcher GUI default and engine syntax repair

- version / date: v265 / 2026-05-15
- Trigger: the root launcher in v264 still failed because `branch_demo/engine.py` contained a malformed f-string in a runtime digest. The default graphical manager path had also been inverted: `LangSuiteLauncher.sh` launched terminal JDR mode by default instead of the expected manager console.
- Fixed the `engine.py` f-string syntax error so `main.py` imports again.
- Restored `LangSuiteLauncher.sh` as the graphical manager entrypoint by default.
- Kept direct backend-only JDR launch available explicitly through:
  - `./LangSuiteLauncher.sh --jdr`
  - `./LangSuiteLauncher.sh --terminal`
  - `./LangSuiteLauncher.sh --launch`
- Preserved root terminal wrappers:
  - `bash Install-LangSuite.sh`
  - `bash Launch-LangSuite.sh`
  - `bash Stop-LangSuite.sh`
- Updated documentation to distinguish graphical manager entrypoint from direct terminal wrappers.
- Files touched:
  - `branch_demo/engine.py`
  - `LangSuiteLauncher.sh`
  - `readme.md`
  - `qa/linux/README.md`
  - `docs/jdr_launcher_gui_default_and_engine_syntax_repair_guide.md`
  - `v265_launcher_gui_default_and_engine_syntax_repair_pass_report.md`
  - `tests/test_v264_root_launcher_wrappers_and_conversation_momentum.py`
  - `tests/test_v265_launcher_gui_default_and_engine_syntax_repair.py`
- Validation:
  - shell syntax OK
  - py_compile OK
  - node checks OK
  - v264+v265 targeted tests: `7 passed`
  - v245-v265 targeted tests: `53 passed`
- Next weakness:
  - perform a real local browser corridor check with the repaired launcher, then continue the live table turn/conversation/provider-streaming branch.

## v266 — Browser manager fallback without Tkinter

- version / date: v266 / 2026-05-15
- archive: `jdr_v266_browser_manager_fallback_without_tkinter.tar.gz`

### Why

The default launcher was restored to the graphical manager in v265, but on the user's machine the active Homebrew Python lacked `_tkinter`. The result was a polite fallback message rather than a graphical console. For this branch, the graphical console is expected to remain the base path.

### What changed

- Added `qa/browser_launcher.py`, a local browser manager using only Python stdlib.
- `./LangSuiteLauncher.sh` still attempts the native Tk manager first.
- If Tkinter is unavailable, `qa.launcher_core` opens the browser manager fallback.
- Added explicit `./LangSuiteLauncher.sh --browser-manager` / `--web-manager`.
- Kept direct terminal launch through `--jdr`, `--terminal`, and `--launch`.
- Documented the fallback in Linux README and `docs/jdr_browser_manager_fallback_without_tkinter_guide.md`.

### Validation

- `py_compile` on launcher/backend modules.
- `bash -n` on shell entrypoints.
- `node --check` on play/table/memory static scripts.
- `tests/test_v266_browser_manager_launcher_fallback.py`.

## v267 — Table-first narrative feed and collapsed live lobby

- version / date: v267 / 2026-05-17
- archive: `jdr_v267_table_first_narrative_feed.tar.gz`
- Trigger: after launch, the player/host was still seeing a salon-like surface with too much visible operational detail, while the LLM/MJ text was produced but not rendered prominently.
- Added `_build_table_narrative_feed` backend helper.
- Exposed `tableNarrative` in `/view` and `/sync`.
- Added a central **Récit de table** section on `/table`.
- Fixed `/table` live refresh so it works without a claimed `seatId`; spectator/host arrivals can now read the scene while remaining read-only.
- Collapsed join/lobby/state panels by default in `in_play`; they remain accessible via header toggles.
- Filtered runtime-like NPC propagation/rumor telemetry out of the player-facing narrative feed and transcript.
- Files touched:
  - `branch_demo/engine.py`
  - `branch_demo_static/table.html`
  - `branch_demo_static/play-assets/table.js`
  - `branch_demo_static/play-assets/play.css`
  - `docs/jdr_table_first_narrative_feed_guide.md`
  - `v267_table_first_narrative_feed_pass_report.md`
  - `tests/test_v267_table_first_narrative_feed.py`
- Validation:
  - py_compile OK
  - node checks OK
  - shell syntax OK
  - targeted v245-v267 tests: `59 passed`
- Next weakness:
  - branch live turn-time streaming so MJ/PNJ text can appear progressively instead of only after request completion.

## v268 — Turn compute amortization and hidden regie

- version / date: v268 / 2026-05-18
- archive: `jdr_v268_turn_compute_amortization_and_hidden_regie.tar.gz`
- Trigger: player-facing narrative was cleaned in v267, but NPC propagation/rumor/credibility systems must still happen; live play also needs computation spread across turns rather than one turn taking nothing and another taking fifteen minutes.
- Added `turn_compute_pacing_policy_v1` with explicit separation between:
  - long pre-game generation accepted by the table;
  - amortized live turn computation.
- Added `state.turnComputation` / `turn_compute_amortization_v1`.
- Added hidden compute jobs after utterances, action resolutions, and manual conversation continuations.
- Added short server-side slices that complete backstage jobs during sync/session reads and immediately after table outputs.
- Added occasional MJ-facing narrative pulses so the table receives small outputs while the runtime prepares the next beats.
- Added `hidden_regie_ledger_v1` so NPC propagation, rumeurs, credibility and dynamic credibility remain auditable while hidden from the central player narrative.
- Exposed `turnComputation` and `hiddenRegie` through `turnLoop` in `/view` and `/sync`.
- Added setup controls for preparation duration and live-turn pacing budget.
- Updated the collapsed table regie drawer with compute and hidden-regie summaries.
- Files touched:
  - `branch_demo/engine.py`
  - `branch_demo/router.py`
  - `branch_demo_static/play.html`
  - `branch_demo_static/play-assets/play.js`
  - `branch_demo_static/play-assets/table.js`
  - `docs/jdr_turn_compute_amortization_and_hidden_regie_guide.md`
  - `v268_turn_compute_amortization_and_hidden_regie_pass_report.md`
  - `tests/test_v268_turn_compute_amortization_and_hidden_regie.py`
- Validation:
  - py_compile OK
  - node checks OK
  - focused v260-v268 tests: `12 passed`
  - targeted v245-v268 tests: `61 passed`
- Next weakness:
  - wire incremental turn-time streaming so MJ/PNJ output can arrive progressively during a live turn without breaking recovery-first provider behavior.

## v269 — Live turn streaming MJ / PNJ / PJ IA

- version / date: v269 / 2026-05-18
- archive: `jdr_v269_live_turn_streaming_mj_pnj.tar.gz`
- objectif: rendre les voix MJ/PNJ/PJ IA audibles pendant les tours, sans attendre systématiquement la fin complète d’un appel provider local ou cloud.

### Changements

- Ajout `state.turnStream` (`live_turn_provider_stream_v1`).
- Ajout endpoint SSE `/api/play/sessions/{session_id}/turn/stream`.
- Branchement streaming dans `_call_provider_with_runtime_cfg` pour `gm_presenter`, `npc_director`, `companion_director`, `narrator`.
- Ajout de budgets live `live_turn_provider_budget_v1`.
- Ajout UI table `#table-live-turn-stream` avec texte provisoire.
- Le récit final reste consolidé dans `tableNarrative`.
- Les événements cachés v268 restent actifs dans `hidden_regie_ledger_v1`.

### Fichiers principaux touchés

- `branch_demo/engine.py`
- `branch_demo/router.py`
- `branch_demo_static/table.html`
- `branch_demo_static/play-assets/table.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v269_live_turn_streaming_mj_pnj.py`
- `docs/jdr_live_turn_streaming_mj_pnj_guide.md`
- `v269_live_turn_streaming_mj_pnj_pass_report.md`

### Validation

- focused v260-v269: `12 passed`
- targeted v245-v269: `63 passed`

### Limites

- Pas encore de QA navigateur Playwright.
- Le streaming live reste process-local et SSE ; pas encore de queue distribuée.


## v270 — Relances tampon MJ et micro-événements faible charge

- Added `branch_demo/table_buffer_events.py` with `table_buffer_events_v1`.
- Extended `turnComputation.policy.liveTurnComputation.tableBufferEvents` so the MJ can emit table-talk prompts or low-load scene events while hidden turn computation continues.
- Added `turn_buffer_event` history/narrative entries labelled `Relance MJ`; these are player-facing beats, not progress telemetry.
- Kept guardrails: no action resolution, no fake turn advance, no model/provider leak, no replacement of pending roll or reaction windows.
- Surfaced the buffer state in the collapsed `/table` regie details without adding a new permanent player panel.
- Added guide: `docs/jdr_table_buffer_events_and_low_load_regie_guide.md`.

## v271 — Full launch corridor QA to turn 2

- version / date: v271 / 2026-05-22
- archive: `jdr_v271_full_launch_corridor_turn2_qa.tar.gz`
- objective: run a QA pass through the realistic first-session path from provider validation to the second round.
- Added an API-level corridor test covering provider validation, staged bootstrap, random/vote launch options, one human player, one AI player, lobby join, lobby votes, ready state, first async preparation, `in_play`, live roleplay/generation intersection and continuation to round 2.
- Documented the important distinction between speech-only roleplay and turn-consuming action:
  - speech can trigger MJ/PNJ output, table-buffer events and amortized computation;
  - round advancement still requires a mechanical action, roll resolution, AI advance or explicit skip.
- Recorded the correct phase route: `/api/play/sessions/{sessionId}/lobby/advance`.
- QA test now selects legal human actions from `turnLoop.turnOrder[*].legalActionIds` instead of hardcoding a single action.
- Files added:
  - `tests/test_v271_full_launch_corridor_turn2_qa.py`
  - `docs/jdr_full_launch_corridor_turn2_qa_guide.md`
  - `v271_full_launch_corridor_turn2_qa_pass_report.md`
- Validation:
  - targeted v268-v271 QA tests pass.
- Next weakness:
  - add a browser/Playwright pass for visible frontend state transitions: provider validated, create enabled, waiting room, votes, ready indicator, generation progress, table opening and round-2 arrival.

## v272 — Native Tkinter launcher restore

- version / date: v272 / 2026-05-23
- archive: `jdr_v272_native_tkinter_launcher_restore.tar.gz`
- Trigger: restore the graphical Tkinter launcher as the obvious primary launcher after recent QA/launch passes and the browser-manager fallback.
- Clarified `LangSuiteLauncher.sh` default as native Tkinter graphical manager.
- Added explicit native-manager aliases: `--gui`, `--manager`, `--tkinter`.
- Kept direct terminal JDR launch on `--jdr`, `--terminal`, `--launch`.
- Kept browser manager as fallback/explicit rescue path only, not as the default product identity.
- Added Tkinter preflight truth: `Tkinter importable by current Python: True/False`.
- Updated Windows `.bat` wrappers to forward arguments to the Python launcher.
- Files touched:
  - `LangSuiteLauncher.sh`
  - `LangSuiteLauncher.bat`
  - `qa/windows/manager.bat`
  - `qa/launcher_core.py`
  - `qa/linux/README.md`
  - `docs/jdr_native_tkinter_launcher_restore_guide.md`
  - `tests/test_v272_native_tkinter_launcher_restore.py`
  - `v272_native_tkinter_launcher_restore_pass_report.md`
- Validation:
  - py_compile launcher/backend touched surfaces OK.
  - targeted launcher tests v263-v266 + v272: `20 passed`.
  - focused recent v268-v272 tests: `12 passed`.
  - full `pytest -q` attempted but blocked during collection by missing optional `langchain_core` in legacy tests v30/v32/v38/v39.
- Boundary:
  - no gameplay/runtime/provider behavior changed.

## v275 — Round 3 et réponse narrative des PJ IA

- Corridor : `1 humain + 2 PJ IA + MJ IA`.
- Rotation réelle corrigée autour de `turnCursor = 0`.
- Deux rounds complets, quatre actions IA, retour à l'humain au round 3.
- Contexte explicite `ai_player_narrative_response_v1` reliant chaque action IA
  au dernier apport humain et à la dernière conséquence narrative publique.
- Les jets publics demandés par les actions automatisées sont résolus par le PJ
  IA concerné ; les réactions humaines restent sous contrôle humain.
- Test : `tests/test_v275_round_three_ai_narrative_response.py`.
# v276 — Clarification prompt-to-prompt pour MJ/PJ IA

- Ajout d’un juge de clarté suivi d’une reformulation contextualisée pour le
  destinataire IA.
- Une entrée ambiguë ne produit ni conséquence, ni jet, ni dépense d’action.
- Boucle bornée par répétition, vote humain lié au siège ou nombre maximal
  d’essais configuré.
- Retry d’un PJ IA après demande du MJ IA et projection joueur expurgée.
- Validation locale : 5 scénarios v276, 2 régressions v275, compilation Python
  et syntaxe JavaScript réussies ; pytest/FastAPI indisponibles dans
  l’environnement courant.

## v277 — Authoritative Session Command Boundary & Representative Solo Gate

- Produit renommé **Graphwrite-RPG 0.2.77**.
- Ajout d'une frontière de commandes de session avec `X-Command-Id`, `X-Expected-Revision` et capability opaque.
- Migration SQLite additive : révision/lease + `session_commands`, `session_events`, `provider_effects`, `session_capabilities`.
- Les mutations principales de table passent derrière OCC/idempotence ; conflit obsolète = 409 au lieu d'un écrasement silencieux.
- Capability joueur liée au siège/acteur ; capability opérateur délivrée au bootstrap ou via le code régie.
- Lobby public expurgé des `joinCode`/`managerCode`; le joueur retire le code de l'URL après join.
- Échec provider/handler : restauration du snapshot pré-commande, effet marqué `failed`, retry du même `commandId` possible sans double commit.
- Nouveau gate sécurisé : 1 humain + Bram + Sable + MJ IA, clarification v276, comportements distincts, round >= 5, jet, confidentialité, concurrence, retry, save et reprise.
- Les tests historiques utilisent uniquement le flag explicite `GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=1`; la voie normale et les tests v277 restent sécurisés par défaut.
- Pas de rewrite de `engine.py`, pas de hosted multiplayer revendiqué, pas de nouvelle sophistication narrative dans cette passe.

## v278 — Durable Provider Effects & Crash Replay Gate

- Version produit : **Graphwrite-RPG 0.2.78**.
- Les appels provider réels d’une commande autoritative obtiennent désormais des slots déterministes, un request hash et un résultat durable.
- Une réponse sync ou un stream complet persisté avant crash est rejoué localement après restart, sans second appel modèle.
- Un appel mort pendant le réseau devient `interrupted` et peut être réémis ; la propriété garantie porte sur l’application canonique exactement une fois, pas sur le nombre d’invocations distantes.
- Les erreurs provider déjà absorbées par un fallback passent en `handled_failure`, ce qui permet de rejouer le même chemin après crash.
- Ajout d’owners de boot/process sur les leases pour reconnaître immédiatement le travail orphelin après restart.
- Ajout de `/authority/recover-stale` pour récupération opérateur explicite.
- Les diagnostics exposent statuts, compteurs, hashes et révision appliquée sans exposer prompts ni corps de réponse.
- QA v278 : 6 tests de crash/replay/redaction ; v277 : 5 tests ; historique JDR : 103 tests ; smoke HTTP : vert séparément.

## v279 — Behavioral Economy & Pacing

- Version produit : **Graphwrite-RPG 0.2.79**.
- Nouvelle politique comportementale explicite : MJ `direct` par défaut, conversation `recipient_first`, chemins legacy conservés pour A/B.
- Clarification par défaut passée à `hybrid_single_pass` : tri local conservateur, zéro appel pour le clair/manifeste, un seul contrôle sémantique pour les références contextuelles courtes.
- Le contrôle de compréhension n'utilise plus l'objectif privé ou la biographie du destinataire pour interpréter l'intention du locuteur.
- Une parole explicitement adressée à un PJ/PNJ IA reçoit une réponse directe du personnage sans commentaire MJ automatique préalable.
- Une parole ambiante non adressée reste une réaction de scène MJ et ne choisit plus arbitrairement un second répondant IA.
- Les répliques personnages acceptent les questions naturelles tout en restant privées de pouvoir d'arbitrage/canon.
- Le pipeline MJ normal devient résolution déterministe → une génération composite ; `rules → narrator → GM` reste disponible via `layered_legacy`.
- Le prompt MJ live ne recopie plus l'intégralité du `scenarioFrame` d'ouverture et utilise une projection compacte de la préparation active.
- Nouveau `qa/jdr_behavior_economy_probe.py` : fixture actuelle, conversation claire 1 appel contre 4 legacy ; résolution MJ 1 contre 3 legacy.
- L'avance automatique IA est différée : sans lease/scheduler autoritatif, plusieurs clients pourraient lancer la même progression et créer des courses OCC inutiles.
- QA finale : 103 tests historiques, 18 tests v277-v279, smoke HTTP réel vert, metadata API `0.2.79`.

## v280 — Longitudinal Character Agency & Branch Fidelity

- Version produit : **Graphwrite-RPG 0.2.80**.
- Correction majeure : les champs `biography`, `privateObjective`, `secret` et autres données comportementales/privées d'un roster personnalisé survivent désormais à `_normalize_actor`.
- Les prompt kits propres aux personnages déjà matérialisés dans le `promptDossier` sont réellement utilisés pour les tours PJ IA/PNJ.
- Ajout d'une trajectoire publique courte (`actorBehaviorRuntime`) pour réduire répétitions et convergence sans critic/judge supplémentaire.
- Politique par défaut : `companionAgencyMode=independent_character`, désaccord/contre-proposition autorisés, `companionDiversityGuard=true`.
- Suppression par défaut du double-agir implicite `_companion_support_turn` / `_npc_pressure_turn` lorsque les acteurs possèdent déjà leurs tours ; escape hatch `ambient_legacy`.
- MJ direct toujours à un appel, avec `follow_player_branch` et `commit_consequence` pour respecter bifurcations et échecs canoniques.
- La réparation des données privées a révélé puis permis de corriger une fuite dérivée via `lastMemoryContext`; la projection scrubbe maintenant les copies narratives privées des autres acteurs sans masquer les IDs publics.
- Nouveau probe synthétique longitudinal : round 6, 11 actions IA, 5 premiers choix uniques par acteur, Jaccard croisé moyen 0.0435, un seul appel compagnon par tour, aucune fuite privée, un seul appel MJ pour bifurcation/échec.
- QA : 103 historiques verts ; v277 5/5 ; v278 6/6 ; v279 7/7 ; v280 8/8 ; smoke HTTP vert. Le wrapper monolithique du harness continue de dépasser sa durée après v277, les étages postérieurs sont donc validés séparément.

## v281 — Canonical timeline, temporal facts and role-scoped beliefs

- Product version: **Graphwrite-RPG 0.2.81**.
- Added `canonicalTimeline`, versioned `canonicalFacts`, and `actorBeliefRuntime`.
- Mechanical resolutions commit canonical events only after deterministic state mutation.
- Speech/replies are witnessed events, not automatically world facts.
- Fact supersession can remain private, allowing different actors to hold different current beliefs.
- AI actor prompts receive only bounded temporal context visible to that actor.
- GM receives bounded authoritative temporal context; lexical/RAG memory is explicitly non-authoritative.
- Raw temporal stores are removed from player state; `view.temporalMemory` exposes only the viewer projection.
- Pre-v281 saves use a truthful `legacy_snapshot_import` checkpoint with no invented chronology.
- No extra model calls introduced.
- QA: historical block 103/103; v277 5/5; v278 6/6; v279 7/7; v280 8/8; v281 8/8; v279/v280/v281 probes green.

## v282 — Canonical consequences & generation-cost control

- Product version: **Graphwrite-RPG 0.2.82**.
- Added seven typed consequence families on top of the v281 canonical timeline: commitments, possession/transfers, injuries/healing, clues, relationships/conflicts, NPC status and location state.
- Deterministic health/inventory/social changes commit without model calls.
- Added explicit authoritative commit/read API with actor-scoped visibility.
- Added generation-cost policy profiles `economy`, `balanced`, `rich`, `custom`, separated into pre-game/live/canonicalization limits.
- Profile changes in live regie preserve prior usage; named profile changes load a clean preset rather than inheriting stale expanded values.
- Balanced/Rich may collect 1/3 consequence proposals inside the existing GM call. Auxiliary metadata is split before role normalization.
- Shared proposals auto-commit only after exact evidence grounding plus structural validation; private/ungrounded proposals remain pending.
- No additional provider call is introduced by consequence canonicalization.
- QA: historical/security/privacy 103/103; v277-v282 selected 48/48; v279-v282 probes green; real HTTP smoke green at five turns/save on API 0.2.82.

## v283 — Character development from canonical history

- Product version: **Graphwrite-RPG 0.2.83**.
- Targeted audit found that relationship drama, relationship maps/arcs, private objectives, social posture, recent-choice behavior memory and canonical relationship/commitment consequences already existed but were disconnected.
- Added a derived `characterDevelopmentRuntime`; it is explicitly not independent canon.
- Existing directional `relationshipMap` seeds canonical relationship perspectives once; existing canonical records win.
- Fixed historical relationship-ID normalization mismatch (`_` actor IDs vs `-` consequence IDs).
- Fulfilled/broken commitments now shift only an observing beneficiary's directional trust; private unseen vows do not magically alter trust.
- Baseline `privateObjective` is preserved; current priorities can temporarily become active commitment, broken-promise repair, injury pressure, relationship conflict/trusted coordination or known clue.
- Existing `relationshipArcSeeds` are reused as derived `initial_balance` / `stress_test` / `reckoning` questions and never force canon.
- Canonical relationship perspective now affects existing social posture/mechanical modifiers.
- No planner/critic/reflection call added; development context is injected into the existing character call.
- QA: v283 12/12; v277-v283 selected 60/60; historical/security/privacy 103/103; v279-v283 probes green before final packaging.

## v284-1 — Depth of evolution

- Product version: **Graphwrite-RPG 0.2.84.1**.
- Audited existing character machinery before adding runtime semantics: private objectives, personal history, adversity, retention, directional relationship maps, relationship drama/arcs, social posture, actor behavior history, v281 beliefs, v282 consequences and v283 current development.
- Added `characterEvolutionRuntime` as a derived, reconstructible level between canonical history and v283 current priorities.
- Durable promotion is conservative: repeated canonical evidence across distinct rounds, or an explicitly durable major/transformative canonical signal.
- Reuses directional relationship fact history for loyalty/aversion consolidation rather than introducing a second relationship model.
- Added explicit, bounded development-signal vocabulary: aversion, loyalty, internalized debt, value shift, goal revision.
- Goal abandonment is never inferred from non-pursuit; baseline objective is preserved and only suppressed/replaced by explicit canonical evidence.
- Same-call GM proposals cannot auto-commit durable development signals.
- Durable adaptations can be challenged or retired while preserving evidence provenance.
- Player view exposes only the current actor's evolution projection.
- No extra model calls; v284-1 synthetic probe remains one provider call per actor decision.

## v284-2 — Evidence quality, causal episodes & ambivalence

- Product version: **Graphwrite-RPG 0.2.84.2**.
- Audited v284-1 before extending it; retained the same durable-evolution lifecycle and truth boundary.
- Added deterministic `development_evidence.py` rather than a psychology/model layer.
- Generic failures explicitly produce no psychological inference.
- Repeated hostile injury requires an identified hostile/betraying source plus distinct `incidentId` episodes; updates of the same incident count once.
- Repeated costly support can derive `internalized_debt` only when structured canonical cost is tied to the helper.
- Trusted high/extreme fulfilled commitments move beneficiary trust +2; same-call GM proposals cannot claim this bonus.
- Added durable `ambivalence` for genuinely oscillating directional relationships, avoiding simultaneous central loyalty+aversion.
- Added `episodeKey` deduplication to trusted explicit development signals.
- Same-call GM proposal sources are excluded from durable structured-evidence synthesis.
- No database migration; v284-1 saves rebuild the derived runtime without inventing missing historical causality.
- 10 new v284-2 tests; historical supported block 103/103; modern v277–v284-2 block 83/83 during development validation.
- v279–v284-2 structural probes green; v284-2 remains zero-extra-model-call.

## v285 — Deterministic outcomes & AI economy

- Product version: **Graphwrite-RPG 0.2.85**.
- Audited the physical, social and reaction resolution paths before optimizing provider use.
- Found repeated public work on many physical/social outcomes: deterministic runtime exposition existed after a GM provider call.
- Added a profile-adaptive deterministic-outcome policy instead of a blanket provider-disable switch.
- Economy uses local exposition for complete non-semantic mechanics but keeps semantic/freeform/search/social generation; Balanced keeps semantic + major outcome enrichment; Rich remains fully generative.
- Added reaction-local exposition because this path previously depended on the GM response for visible feedback.
- Added additive generation-cost runtime v2 counters for intentionally avoided calls/output ceilings; prior v282 usage survives migration.
- Connected a genuine causal path to v284-2: failed reactions to an explicit attack can record the known source actor on a canonical injury incident. Unknown causes remain unknown.
- Added a structural probe: four representative outcomes produce provider/avoided patterns `economy 1/3`, `balanced 2/2`, `rich 4/0`; the reaction probe uses zero provider calls and retains causal attacker metadata.
- No extra inference call added and no monetary/token-billing claim introduced.

- Final validation: supported historical block 103/103; v277–v285 block 93/93; v279–v285 probes green; real HTTP smoke green at 5 turns/save on API 0.2.85.

## v286 — Narrative-First Adjudication & Generative Economy

- Product version: **Graphwrite-RPG 0.2.86**.
- Corrected v285 doctrine: deterministic outcome exposition is fallback/evidence, not the normal replacement for the GM.
- Added same-call `<gm_ruling>` contract and ruling-before-canon action/reaction flow.
- Default `adaptive` authority supports reasoned bounded adjustment; optional `table_fiat` can modify or waive the current ruling; `advisory_only` keeps mechanics strict.
- Direct pipeline remains one GM call; `layered_legacy` remains explicit for A/B/regression.
- Prevented duplicate public GM exposition after a successful narrative-first beat.
- Economy reserves one provider-call slot per resolved turn for the GM narrative beat; AI/auxiliary work cannot starve it.
- Setup now exposes GM authority mode; regie shows adjudication mode and adapted/total rulings.
- v285 local deterministic probe retained under explicit `deterministic_local_legacy`.
- Final validation: historical 103/103; v277–v286 103/103; all v279–v286 probes green; HTTP smoke green on API 0.2.86.
