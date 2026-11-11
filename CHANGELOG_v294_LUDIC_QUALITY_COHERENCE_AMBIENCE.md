# Graphwrite-RPG v294 — Ludic Quality, Coherence & Ambience

Version : **0.2.94**

## Added

- `branch_demo/ludic_quality.py`:
  - bounded hidden live-play runtime;
  - rhythm phase selection;
  - sensory-channel and table-invitation rotation;
  - revelation ceilings based on time and distinct lead engagement;
  - front/lead recency and anti-monopoly selection;
  - player-branch persistence cues;
  - canonical continuity cue selection;
  - high-pressure climax cadence instead of permanent climax prose.
- One-hour-equivalent QA campaigns:
  - Investigation/Horror realistic: 20 turns, 2 AI PCs;
  - Fantasy Adventure: 18 turns, 3 AI PCs;
  - Cyberpunk Edge: 20 turns, 2 AI PCs.
- Reproducible QA tools:
  - `qa/jdr_one_hour_multi_mode_playtest.py`;
  - `qa/jdr_ludic_quality_analyzer.py`;
  - `qa/render_v294_playtest_transcripts.py`;
  - `qa/run_v294_ludic_quality_campaign.sh`.
- Shipped baseline/final metrics and three readable transcripts under `qa/artifacts/v294/`.
- Dedicated v294 regression tests.

## Changed

- The live GM prompt receives one compact deterministic ludic-quality frame per beat.
- Scenario material selection now balances relevance with recency and front diversity.
- Revelation stages progress from concealed to suggestive, converging, then earned partial truth; they remain ceilings rather than forced reveals.
- Canonical location transformations are reused by the GM narrative when the current action makes them relevant.
- Player branches remain active for several beats instead of being acknowledged once and forgotten.
- Near-climax scenes alternate climax, pressure, exploration, relationship and breathing beats rather than repeating a permanent finale tone.
- `ludicQualityRuntime` is treated as backstage state and removed from player projections.

## Fixed

- Repeated generic `Que faites-vous ?` loop in long scripted sessions.
- Repeated opener and two-channel atmosphere loop.
- Front monopolization when one highly relevant lead remained repeatedly selected.
- Boolean continuity values disappearing from prompt cues (`accessible:false` / `accessible:true`).
- False branch detection for phrases such as “mettre une explication à l’épreuve au lieu de la croire”.
- Excessive consecutive revelation/climax beats.
- Long QA artifact serialization overhead caused by retaining full hidden prompts and full session snapshots.

## QA outcome

- **58 turns** across three modes.
- **7 AI player seats**.
- **58 GM beats**, one per resolved turn.
- **0 stalls**.
- **0 hidden-truth leaks**.
- **0 genre-contamination findings**.
- **0 generic table-question loops**, versus 60 in the pre-v294 baseline.
- Mean unique opener ratio: **0.100 → 0.844**.
- Mean unique invitation ratio: **0.050 → 0.759**.
- Four sensory channels exercised in every mode.
- Two successive canonical location states reused in prompts and public narration in every mode.
- v294 dedicated tests: **9/9 passed**.
- v277–v294 modern regression blocks: **182/182 passed**.
- Supported historical block: **102 passed, 1 known v271 helper deselected**.
- Real HTTP smoke: **Graphwrite-RPG 0.2.94**, save/resume corridor green.
- Delta from v293: **17 files added, 5 modified, 0 removed**.

## Scope truth

The long campaigns use a scripted, instrumented provider. They validate runtime wiring, prompt contracts, pacing controls, scenario use, continuity, privacy, and resistance to obvious repetition. They do **not** claim that a particular production LLM is fun, literary, or capable of sustaining an excellent hour of human play without further real-model and human evaluation.
