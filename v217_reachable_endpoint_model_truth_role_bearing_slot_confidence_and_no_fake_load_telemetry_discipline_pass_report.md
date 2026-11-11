# v217 — reachable-endpoint model truth, role-bearing slot confidence, and no-fake-load-telemetry discipline pass report

## Summary

This pass adds a bounded **slot model-truth** layer on top of v215/v216.

The branch already knew how to say:

- whether a slot was configured,
- whether a slot looked hot/cold/ambiguous,
- and whether a bounded runtime probe could reach the endpoint.

What it still could not say honestly enough was:

- whether a reachable endpoint justified any claim about the named model,
- and whether a slot should be treated as the strongest current **role-bearing** path.

This pass resolves that gap without drifting into fake load telemetry.

## What changed

### 1. New bounded slot model-truth helper

Added:

- `branch_demo/slot_model_truth.py`

This helper derives per-slot rows such as:

- `configured_model_only`
- `reachable_endpoint_model_unconfirmed`
- `role_bearing_limited`
- `role_bearing_confident`
- `unreachable_role_path`

plus blocked states already known from v215/v216.

It also emits:

- `roleBearingConfidence`
- `roleBearingConfidenceLabel`
- `noFakeLoadTelemetry`
- bounded guidance text

### 2. Runtime/regie bundle now exposes slot model truth

Updated:

- `branch_demo/engine.py`

The runtime now refreshes and surfaces:

- `slotModelTruth`

The GM regie bundle now exposes:

- `slotModelTruth`
- enriched `directorRoles[*].slotModelTruthState`
- enriched `directorRoles[*].roleBearingConfidence`

### 3. Catalog now exposes model-truth enums

Updated:

- `branch_demo/content.py`

The play catalog now includes:

- `slotModelTruthStates`
- `roleBearingConfidenceStates`

### 4. Prep/regie shell now shows model-truth summaries

Updated:

- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`

New summary surfaces:

- `director-slot-model-truth-summary`
- `regie-slot-model-truth-summary`

### 5. Waiting truth now appears on game surfaces without model leakage

Updated:

- `branch_demo_static/play.html`
- `branch_demo_static/table.html`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/table.js`
- `branch_demo_static/play-assets/play.css`

Added lightweight activity banners:

- `play-runtime-activity`
- `table-runtime-activity`

These banners now reflect waiting truth using fiction-compatible language such as:

- “Le MJ prépare la suite…”
- “Le monde répond…”

They do **not** name the model or the hidden LLM.

## Files changed

- `branch_demo/slot_model_truth.py`
- `branch_demo/content.py`
- `branch_demo/engine.py`
- `branch_demo_static/play.html`
- `branch_demo_static/table.html`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/table.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v217_reachable_endpoint_model_truth_role_bearing_slot_confidence_and_no_fake_load_telemetry.py`
- `docs/jdr_reachable_endpoint_model_truth_role_bearing_slot_confidence_and_no_fake_load_telemetry_discipline_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_paper_first_play_shell_guide.md`
- `docs/jdr_player_portal_live_mirror_guide.md`
- `docs/jdr_lab_notebook.md`
- `v217_reachable_endpoint_model_truth_role_bearing_slot_confidence_and_no_fake_load_telemetry_discipline_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/slot_model_truth.py branch_demo/content.py branch_demo/engine.py`
- `python -m py_compile tests/test_v217_reachable_endpoint_model_truth_role_bearing_slot_confidence_and_no_fake_load_telemetry.py`
- `node --check branch_demo_static/play-assets/play.js`
- `node --check branch_demo_static/play-assets/table.js`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v217_reachable_endpoint_model_truth_role_bearing_slot_confidence_and_no_fake_load_telemetry.py tests/test_v216_bounded_slot_reachability_probe_launch_runtime_distinction_and_no_monitoring_console_truth.py tests/test_v215_slot_readiness_truth_warm_cold_ambiguity_and_live_fallback_guidance.py tests/test_v214_runtime_fault_containment_role_fallback_ladders_output_validation_and_no_hard_stop_play_continuity.py tests/test_v129_ai_routing_and_actor_rag.py`
  - result: `21 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py tests/test_v145_paper_first_player_portal.py tests/test_v146_player_portal_live_mirror.py tests/test_v147_player_portal_transcript_clarity.py tests/test_v148_player_portal_table_preset.py tests/test_v209_play_shell_layout_discipline.py tests/test_v153_physical_resolution_and_play_table_handoff.py`
  - result: `27 passed`

## Honest note

This pass still does **not** prove:

- actual model residency,
- exact warmness,
- exact first-token latency,
- or exact model identity behind a generic reachable endpoint.

It only adds a more honest bounded distinction between:

- named model,
- reachable endpoint,
- and current role-bearing confidence.

## Next weakness

The next weakness is the **turn-phase truth of waiting itself**:

- distinguishing a short harmless delay,
- a bounded generation wait,
- and a continuity-threatening stall,

while keeping the play surface readable and non-technical.
