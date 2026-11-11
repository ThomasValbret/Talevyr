# v250 pass report — Provider stability, party code, and launch ambience

## Summary

This pass focuses on launch reliability and player-facing waiting-room clarity.

It does not add a new game mode. It strengthens the existing path:

```text
provider validated → game created → visible party code → waiting room → ambience rail → countdown → first scene
```

## Implemented

### 1. Provider validation restoration

The frontend now persists successful provider validation in `sessionStorage` for the exact provider fingerprint.

If the host returns backward and the provider/model/baseUrl/apiKeyEnv did not change, the green provider state is restored.

If the backend restarted and no longer knows the token, launch remains backend-protected and will require revalidation.

### 2. Party code made visible

The launch room now has a dedicated party-code card:

- big join code;
- copy code button;
- copy player link button;
- player link;
- table link;
- guidance that the manager code stays host-side.

Backend `lobby` now also exposes `joinCode` and `managerCode` directly, and `launchCorridor.partyCode` contains a structured code/link summary.

### 3. Interactive ambience progress rail

The launch corridor now exposes scenario-themed progress steps.

The frontend renders them as clickable phase buttons with labels like:

- création du monde;
- polissage de l’histoire;
- habillage des PNJ;
- noyautage du gouvernement;
- entraînement des troupes auxiliaires;
- recharge des réservoirs de la navette;
- première scène.

The chosen wording depends on coarse scenario/world cues.

### 4. Countdown before first scene

Clicking **Première scène** now shows a short countdown before the backend phase advances to `in_play`.

### 5. Provider diagnostics

`launchCorridor.providerDiagnostics` now exposes compact truth about configured/validated slots, fallback roles, and generalist routing.

## Validation

Performed:

```bash
/usr/bin/python3 -m py_compile branch_demo/providers.py branch_demo/ai_launch_plan.py branch_demo/router.py branch_demo/engine.py branch_demo/content.py main.py tests/test_v250_provider_stability_party_code_and_launch_ambience.py
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q tests/test_v250_provider_stability_party_code_and_launch_ambience.py
```

## Limits

- No real browser QA/Playwright run in this pass.
- Provider validation restoration is browser-session local only.
- Countdown is a UI pacing device, not a backend progress job.
- Progress labels are ambience/regie text, not LLM/model telemetry.
