# JDR v264 — Root launcher wrappers and conversation momentum

## Purpose

This pass fixes a practical launch problem and continues the live-table game loop.

Two principles are reinforced:

1. **The JDR branch must launch from the project root without depending on Tkinter.**
   The GUI manager remains available, but the default shell path should be backend-only JDR.
2. **After MJ/PNJ response, the table should know what naturally comes next without seeing runtime jargon.**
   Technical route labels stay in the collapsed régie details; the visible table receives an ambient next-step prompt.

## Launch changes

The following root-level wrappers now exist:

- `Install-LangSuite.sh`
- `Launch-LangSuite.sh`
- `Stop-LangSuite.sh`

They delegate to:

- `qa/linux/Install-LangSuite.sh --surface-mode jdr`
- `qa/linux/Launch-LangSuite.sh --surface-mode jdr`
- `qa/linux/Stop-LangSuite.sh`

`LangSuiteLauncher.sh` now defaults to terminal JDR launch. The GUI manager is opt-in:

```bash
./LangSuiteLauncher.sh --gui
# or
./LangSuiteLauncher.sh --manager
```

The recommended path on Linux is now:

```bash
bash Install-LangSuite.sh
bash Launch-LangSuite.sh
bash Stop-LangSuite.sh
```

or directly:

```bash
bash qa/linux/Install-LangSuite.sh --surface-mode jdr
bash qa/linux/Launch-LangSuite.sh --surface-mode jdr
```

## Conversation momentum

The backend now adds a player-facing `conversation_momentum_v1` frame after MJ/PNJ/PJ IA conversation beats.

It is exposed in:

- `state.conversationLoop.conversationMomentum`
- `conversationLoop.lastBeat.conversationMomentum`
- `turnLoop.conversationMomentum`
- `/sync`
- `/view`

The frame contains:

- `status`
- `prompt`
- `suggestedMoves`
- `recommendedNext`
- `canContinueWithoutHuman`
- current active actor reference

It intentionally avoids primary UI terms such as `responseRoute`. Runtime details remain in the collapsed régie block.

## UI behavior

The table card now renders a visible **Suite naturelle** block after the MJ/PNJ response when available.

Examples of visible suggestions:

- répondre en personnage ;
- insister sur un détail ;
- transformer la parole en action ;
- résoudre le jet demandé ;
- faire avancer IA/PNJ.

If the current active actor is automatable, the conversation button changes label to:

```text
Laisser agir IA/PNJ
```

Otherwise it remains:

```text
Faire répondre MJ/PNJ
```

## Non-goals

This is not yet live turn streaming. It does not replace provider recovery. It does not automate all MJ play. It only makes the next beat of the table more legible and playable.
