# JDR v250 — Provider stability, party code, and launch ambience guide

## Purpose

This pass keeps the launch corridor practical and theatrical without inventing fake LLM telemetry.

It addresses three launch problems:

1. provider validation appeared fragile when the host navigated backward;
2. the party code existed backend-side but was too easy to miss;
3. the waiting room needed a visible pre-game counter and an interactive ambience/progress rail.

## Provider validation stability

The frontend now stores a successful provider validation token in `sessionStorage`, keyed by the exact provider fingerprint:

```text
provider | model | baseUrl | apiKeyEnv
```

When the user returns backward to the setup screen, the UI tries to restore the green provider state if the fingerprint is unchanged.

This is deliberately bounded:

- if the provider/model/baseUrl/API env changes, the validation is cleared;
- if the backend has restarted and lost the in-memory validation token, the backend still rejects launch and the user must revalidate;
- the UI never claims a provider is live-loaded, only that this exact launch fingerprint previously answered the validation probe.

## Party code

The lobby summary now exposes:

- `joinCode`;
- `managerCode`;
- `launchCorridor.partyCode`;
- player URL with code;
- table URL with code;
- copy line guidance.

The host launch room now displays a large visible **Code de partie** block with copy buttons.

## Interactive launch ambience rail

`launchCorridor` is upgraded to `launch_corridor_v2` and now includes:

- `progressTheme`;
- `progressSteps`;
- `activeProgressStep`;
- scenario-flavored labels;
- `progressPercent` derived from the active step.

The backend selects a coarse theme from scenario/world/scene text:

- `space_ops`;
- `political_intrigue`;
- `occult_horror`;
- `war_front`;
- `fantasy_quest`;
- `tabletop_generic`.

Examples of displayed step labels include:

```text
Création du monde
Polissage de l’histoire
Habillage des PNJ
Noyautage du gouvernement
Entraînement des troupes auxiliaires
Recharge des réservoirs de la navette
Première scène
```

These labels are explicitly ambience/regie, not model progress telemetry.

## Countdown before first scene

When the host clicks **Première scène**, the frontend now starts a short countdown before sending the final `in_play` phase request.

Default:

```text
5 seconds
```

Backend contract:

```json
"launchCountdown": {
  "enabled": true,
  "seconds": 5,
  "label": "Compte à rebours avant première scène"
}
```

The countdown is intentionally client-side. It is a table pacing surface, not a blocking backend job.

## Provider diagnostics in launch corridor

The launch corridor now exposes compact provider diagnostics:

```text
providerDiagnostics.version = provider_launch_diagnostics_v1
```

It includes configured/validated slot counts, strongest generalist slot, fallback roles, and slot summaries.

## Files touched

- `branch_demo/engine.py`
- `branch_demo_static/play.html`
- `branch_demo_static/play-assets/play.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v250_provider_stability_party_code_and_launch_ambience.py`
- `docs/jdr_lab_notebook.md`
- `v250_provider_stability_party_code_and_launch_ambience_pass_report.md`
