# v264 — Root launcher wrappers and conversation momentum

## Goal

Repair the root launch path as well as the QA launch path, then continue the live table logic by giving players a clear next-beat prompt after spontaneous MJ/PNJ/PJ IA responses.

## Implemented

### Root launcher repair

- Added root-level wrappers:
  - `Install-LangSuite.sh`
  - `Launch-LangSuite.sh`
  - `Stop-LangSuite.sh`
- Changed `LangSuiteLauncher.sh` so default use launches the backend-only JDR mode through `qa/linux/Launch-LangSuite.sh --surface-mode jdr`.
- Kept GUI manager available via:
  - `./LangSuiteLauncher.sh --gui`
  - `./LangSuiteLauncher.sh --manager`
- This avoids making the ordinary JDR launch depend on `_tkinter`.

### Conversation momentum

- Added `conversation_momentum_v1` in `branch_demo/engine.py`.
- Added ambient next-step prompt after conversation beats:
  - player-facing `prompt`;
  - `suggestedMoves`;
  - `recommendedNext`;
  - `canContinueWithoutHuman`.
- Exposed momentum through:
  - `state.conversationLoop.conversationMomentum`;
  - `lastBeat.conversationMomentum`;
  - `turnLoop.conversationMomentum`.
- Added momentum for:
  - normal MJ/PNJ conversation response;
  - roll-gated MJ arbitration;
  - action consequence frame.

### Table UI

- Added visible **Suite naturelle** block under the narrative reply.
- Kept runtime route/trigger inside collapsed **Afficher la régie technique**.
- Adapted the conversation button label when IA/PNJ can continue.

## Files touched

- `LangSuiteLauncher.sh`
- `Launch-LangSuite.sh`
- `Install-LangSuite.sh`
- `Stop-LangSuite.sh`
- `branch_demo/engine.py`
- `branch_demo_static/play-assets/table.js`
- `branch_demo_static/play-assets/play.css`
- `docs/jdr_root_launcher_wrappers_and_conversation_momentum_guide.md`
- `tests/test_v264_root_launcher_wrappers_and_conversation_momentum.py`

## Validation

```text
py_compile OK
node --check table.js OK
bash -n launcher scripts OK
v264 tests: 4 passed
v259-v264 tests: 18 passed
v245-v264 targeted tests: 50 passed
```

## Remaining weakness

- Still no real browser Playwright corridor test.
- Live turn streaming is not implemented yet.
- Root Windows wrappers were not changed in this pass.
