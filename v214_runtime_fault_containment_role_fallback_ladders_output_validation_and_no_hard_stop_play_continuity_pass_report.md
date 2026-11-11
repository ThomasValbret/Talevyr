# v214 — runtime fault containment, role fallback ladders, output validation, and no-hard-stop play continuity pass report

## Summary

This pass adds a bounded runtime survival layer for the covered LLM-facing roles.

The branch still prefers rich role output when providers behave correctly.
But a session should no longer hard-stop merely because one covered role:

- times out,
- becomes unreachable,
- returns malformed JSON/text,
- leaks hidden-prep structure,
- produces the wrong role shape,
- or returns unusable noisy output.

The implementation remains deliberately small.
It does not introduce a self-healing orchestration framework.

## What changed

### 1. New runtime fault-containment helper

Added:

- `branch_demo/runtime_fault_containment.py`

This module now provides:

- bounded role ladders,
- output normalization / repair,
- output validation,
- compact continuity-anchor construction,
- minimum continuity output rendering,
- and bounded runtime event logging helpers.

### 2. GM production path now survives covered role failure locally

Updated:

- `branch_demo/engine.py`

The GM path now:

- stores a playable continuity anchor before rich output attempts,
- contains `rules_arbiter` failure locally,
- contains `narrator` failure locally,
- validates `gm_presenter` output before table injection,
- retries once on the same slot with a tighter prompt when justified,
- can try another configured slot,
- and falls back to a minimum continuity output if no usable GM output survives.

### 3. AI actor auto-text path now validates covered cast-role output

Updated:

- `branch_demo/engine.py`

`npc_director` and `companion_director` output is now validated before being reused as auto-generated actor text.
If unusable, the runtime falls back to the existing deterministic actor-line path instead of trusting garbage.

### 4. Hidden degradation/recovery signal now exists

Updated:

- `branch_demo/engine.py`

The session state now keeps a bounded `runtimeFaultContainment` surface with:

- recent role events,
- last playable continuity anchor,
- last playable table output,
- last recovery marker.

This signal is exposed through the regie bundle, not the normal table surface.

### 5. Director role blueprint now exposes the bounded ladder doctrine

Updated:

- `branch_demo/director_stack.py`

Director role runtime hints now include `faultContainmentLadder` so the role surfaces stay inspectable and truthful.

## Files changed

- `branch_demo/runtime_fault_containment.py`
- `branch_demo/director_stack.py`
- `branch_demo/engine.py`
- `docs/jdr_runtime_fault_containment_role_fallback_ladders_output_validation_and_no_hard_stop_play_continuity_guide.md`
- `docs/jdr_ai_runtime_orchestration_guide.md`
- `docs/jdr_runtime_turn_flow_guide.md`
- `docs/jdr_gm_capability_profiles_and_graceful_degradation_guide.md`
- `docs/jdr_lab_notebook.md`
- `tests/test_v214_runtime_fault_containment_role_fallback_ladders_output_validation_and_no_hard_stop_play_continuity.py`
- `v214_runtime_fault_containment_role_fallback_ladders_output_validation_and_no_hard_stop_play_continuity_pass_report.md`

## Validation

Passed:

- `python -m py_compile branch_demo/runtime_fault_containment.py branch_demo/director_stack.py branch_demo/content.py branch_demo/engine.py`
- `python -m py_compile tests/test_v214_runtime_fault_containment_role_fallback_ladders_output_validation_and_no_hard_stop_play_continuity.py`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v214_runtime_fault_containment_role_fallback_ladders_output_validation_and_no_hard_stop_play_continuity.py`
  - result: `6 passed`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v111_gm_regie_runtime_and_private_views_ui.py tests/test_v112_regie_widgets_and_ai_mj_console.py`
  - result: `5 passed`

## Honest note

This pass does not guarantee recovery from every failure mode.

It covers the most ordinary runtime/provider failures for the covered roles and ensures a bounded survival path.
A coding bug in unrelated runtime logic can still stop the turn.

## Result

The branch now treats covered role output as something to:

- attempt,
- validate,
- repair when honest,
- retry once when justified,
- reroute when a configured alternate exists,
- and degrade to a smaller truthful output when continuity matters more than richness.

## Next weakness

The next structural weakness is now the lack of a tighter coupling between this survival layer and the broader runtime/launch truth surface:

- slot-level readiness,
- warm/cold ambiguity per slot,
- and whether a recommended fallback slot is actually hot enough to be useful at launch time.
