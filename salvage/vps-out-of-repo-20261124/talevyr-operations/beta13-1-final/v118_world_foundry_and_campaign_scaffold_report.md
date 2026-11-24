# LangSuite JDR demo branch — v118 world foundry and campaign scaffold pass

## Scope

This pass starts the requested deeper work on **world creation** rather than character work.
It adds a more structured world/campaign generation layer so the AI GM does not need to reinvent the setting and scenario logic every turn.

## What became real

- Richer **world foundry** output:
  - premise
  - pillars
  - invariants
  - forbidden elements
  - regions
  - factions
  - pressure tracks
  - world questions
  - adventure seeds
  - player-facing brief
  - GM truths / guardrails
- Richer **campaign scaffold** output:
  - visible hook
  - hidden truth
  - fronts
  - revelation ladder
  - contingency routes
  - escape routes
  - opening variations
  - scene templates
  - improvisation guardrails
- Bootstrap now prepares a **stable scenario state** in session memory:
  - prepared scenario summary
  - active front
  - hidden truth
  - contingency routes
  - escape routes
  - pressure tracks
- Project memory seeding now captures the richer world/campaign foundry data.
- World studio and campaign studio now expose more structured preview surfaces instead of only raw JSON.

## Why this matters

The branch now has a better answer to two problems:

1. **small models becoming slow or vague** when they must invent too much at turn time
2. **scenario incoherence** when the GM layer lacks precomputed rails

This pass does not solve everything, but it gives the AI GM and future director stack more stable material to work from before play begins.

## Files changed

- `branch_demo/world_studio.py`
- `branch_demo/campaign_studio.py`
- `branch_demo/content.py`
- `branch_demo/memory_cluster.py`
- `branch_demo/engine.py`
- `branch_demo_static/world-studio.html`
- `branch_demo_static/campaign-studio.html`
- `branch_demo_static/play-assets/world-studio.js`
- `branch_demo_static/play-assets/campaign-studio.js`
- `branch_demo_static/play-assets/play.css`
- `tests/test_v118_world_foundry_and_campaign_scaffold.py`

## Validation

Executed:

```bash
python -m py_compile branch_demo/*.py main.py tests/test_v118_world_foundry_and_campaign_scaffold.py
node --check branch_demo_static/play-assets/world-studio.js
node --check branch_demo_static/play-assets/campaign-studio.js
node --check branch_demo_static/play-assets/play.js
node --check branch_demo_static/play-assets/table.js
PYTHONPATH=. pytest -q \
  tests/test_v118_world_foundry_and_campaign_scaffold.py \
  tests/test_v117_memory_clusters_and_rag_seed.py \
  tests/test_v116_staged_player_lobby_flow.py \
  tests/test_v115_simple_mode_and_language.py \
  tests/test_v114_jdr_launcher_integration.py \
  tests/test_v103_jdr_demo_branch.py \
  tests/test_v94_branch_seam_and_installer.py \
  tests/backend_session_workspace_smoke.py
```

Result:

- **26 tests passed**
- **1 non-blocking warning** (`python_multipart` pending deprecation notice)

## Honest limits

- The world/campaign foundry is still mostly deterministic/procedural, not yet a full multi-instance AI critique loop.
- The AI GM now has better rails, but the system does not yet precompute a deep campaign graph of secrets/factions/locations over many sessions.
- The player-facing `table` page is still earlier than the future full live player seat.
- This pass focused on **world and scenario foundations**, not the requested future mega-pass on characters.

## Best next pass

Continue the world-creation mega-pass with:

- explicit **multi-instance generation lanes** (world proposer / critic / normalizer / scenario weaver)
- stronger separation between:
  - public world brief
  - GM-only world truth
  - scenario hidden truth
  - emergent scene rails
- persistent **front clocks / revelation clocks / faction state**
- richer coupling between world foundry and staged lobby voting

After that, begin the separate mega-pass on **characters**:

- human PCs
- AI PCs
- NPCs
- persistent biographies, motives, wounds, progression, and private knowledge planes
