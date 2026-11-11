# v167 — NPC coalition rupture, rumor contamination, dynamic credibility, and hidden GM prep report

## Summary

This pass extends the embodied NPC runtime in two directions at once:

1. **social second-order shifts** now become explicit runtime frames:
   - coalition rupture,
   - rumor contamination across local / institutional layers,
   - dynamic witness credibility under exposure, fear, and scene pressure.

2. the **GM regie** now gains a bounded hidden preparation layer so the system can compact, prioritize, and prepare the next playable pressure without dumping raw combinatorics into the LLM prompt.

## What changed

### 1. New NPC runtime frames

Added to `branch_demo/npc_runtime.py` and state validation/runtime bundle:

- `lastNpcCoalitionRuptureFrame`
- `lastNpcRumorContaminationFrame`
- `lastNpcDynamicCredibilityFrame`

These are emitted through the normal `note_npc_interaction(...)` path and exported through `npc_runtime_bundle(...)`.

### 2. Richer seed interpretation

The existing NPC profile seeds were extended so the runtime can remain compact while supporting the new social dynamics:

- coalition seeds now expose rupture triggers / secrecy tolerance,
- rumor seeds now expose cross-scope contamination behavior,
- credibility seeds now expose exposure / fear / pressure sensitivity.

### 3. History and runtime projection

New history sources were added through engine append helpers:

- `npc_coalition_rupture`
- `npc_rumor_contamination`
- `npc_dynamic_credibility`

These are visible in the live session history and therefore remain honest runtime outputs rather than silent internal inference.

### 4. Table exposition

`tableExposition` now exposes:

- `npcCoalitionRuptureText`
- `npcRumorContaminationText`
- `npcDynamicCredibilityText`

The table-facing UI can therefore show the new surfaces as scene hints without exposing backend jargon.

### 5. GM regie compression

The regie now includes:

- `rulesNpcCoalitionRuptureCue`
- `rulesNpcRumorContaminationCue`
- `rulesNpcDynamicCredibilityCue`
- `rulesTurnRecapCue`
- `gmSystemPromptKit`
- `gmHiddenPrepSystemPrompt`
- `gmPrepRuntime`
- richer `npcRegieDigest`

This is the important architectural change of the pass:
**the system now tries to prepare the next step for the MJ/LLM instead of only exposing more raw state.**

### 6. Hidden GM prep runtime

A new helper stack was added to `branch_demo/engine.py`:

- `_build_gm_system_prompt_kit(...)`
- `_history_lines_for_gm_prep(...)`
- `_build_gm_hidden_prep_runtime(...)`

`_refresh_runtime_systems(...)` now rebuilds `state['gmPrepRuntime']` so the backstage preparation layer stays in sync after live changes.

### 7. Prompt dossier upgrades

`_build_prompt_dossier(...)` now stores:

- `gmSystemPromptKit`
- `gmHiddenPrepSystemPrompt`

This gives both AI-GM and human-facilitated GM flows explicit backstage constraints:

- what to do,
- what not to do,
- what never to say,
- how prompt seeds / amorces should be used,
- how hidden prep should operate.

### 8. Human GM assist bundle

`_build_human_gm_assist_bundle(...)` now includes the new GM system kit and hidden prep runtime, so a human MJ or co-MJ can benefit from the same compact backstage support surfaces.

### 9. Rules micro-cues

The rules cue-card layer gained:

- `npc_coalition_rupture`
- `npc_rumor_contamination`
- `npc_dynamic_credibility`
- `turn_recap`

This satisfies the recurring pass discipline of adding a small usable MJ/rules aid beyond the strict theme.

### 10. Documentation and manifest

Added / updated:

- `docs/jdr_npc_ruptures_rumor_contamination_and_dynamic_credibility_guide.md`
- `docs/jdr_npc_runtime_schemas_guide.md`
- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
- `docs/jdr_world_and_scenario_generation_guide.md`
- `branch_demo/generation_manifest.py`

## Tests added

Added:

- `tests/test_v167_npc_ruptures_contamination_and_hidden_regie.py`

It validates:

- coalition rupture + rumor contamination,
- dynamic credibility,
- prompt dossier + regie hidden GM prep surfaces,
- cue-card presence for the new runtime and MJ features.

## Validation

### Syntax / compile

Passed:

- `python -m py_compile branch_demo/npc_runtime.py branch_demo/engine.py branch_demo/generation_manifest.py main.py`
- `node --check branch_demo_static/play-assets/table.js`

### Targeted runtime subset

Passed:

- `tests/test_v167_npc_ruptures_contamination_and_hidden_regie.py`
- `tests/test_v166_npc_coalitions_rumors_and_credibility.py`
- `tests/test_v165_npc_competing_fronts_and_contradictions.py`
- `tests/test_v164_npc_fronts_relations_and_multi_inquiry.py`
- `tests/test_v163_npc_promotion_investigation_and_groups.py`
- `tests/test_v162_npc_incarnated_beats.py`
- `tests/test_v160_lightweight_world_memory.py`
- `tests/test_v159_proactive_world_beats.py`

Collected / validated subset count:

- **39 tests**

### Wider regie / docs / compatibility subset

Also checked alongside the pass:

- `tests/test_v110_human_gm_substitution_and_prompt_kits.py`
- `tests/test_v111_gm_regie_runtime_and_private_views_ui.py`
- `tests/test_v112_regie_widgets_and_ai_mj_console.py`
- `tests/test_v104_jdr_campaign_prep_and_slots.py`
- `tests/test_v123_generation_docs_and_reference.py`

Collected subset count with the above:

- **54 tests**

Residual note:

- **1 non-blocking warning** related to `python_multipart`

## Honest note

This pass does **not** claim to deliver a full backstage planning agent.

What is now real is narrower and more useful:

- the regie can detect several important second-order NPC dynamics,
- compress them into bounded frames,
- and prepare compact MJ-facing next-step material instead of forwarding a larger and larger raw prompt surface.

That is the correct direction if we want richer play **without** turning the GM LLM into the garbage collector of the whole runtime.
