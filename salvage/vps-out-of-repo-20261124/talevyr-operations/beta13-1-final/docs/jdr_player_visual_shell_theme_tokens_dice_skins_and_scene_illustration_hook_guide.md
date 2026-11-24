# JDR player visual shell, theme tokens, dice skins, and optional scene illustration hook guide

## Goal

This pass treats the player/table surface as a real tabletop atmosphere surface, not as a command console.

The player shell must remain:

- readable,
- simple,
- paper-first,
- multiplayer-first,
- and visually evocative enough to support the table mood.

The MJ cockpit stays frozen and secondary.

## What changed

### 1. Player visual themes

The `/table` and `/player` client now expose a compact theme selector.

Initial themes:

- `obsidian` — sober dark default, inspired by readable note/table tools.
- `parchment` — occult/fantasy/investigation tabletop surface.
- `orbital` — sci-fi viewport / mission surface.

The theme can also be forced through the URL:

```text
/player?session=<id>&joinCode=<code>&theme=orbital
```

The preference is stored in local storage and never blocks play.

### 2. Theme tokens

The table shell now has player-facing CSS tokens for:

- background,
- panel surfaces,
- borders,
- ink / muted ink,
- accent color,
- table font,
- free dice skin,
- consequence dice skin.

These tokens are limited to `body.tabletop-player-portal`.
They do not change the cockpit or the broader studio.

### 3. Dice skins

Dice now keep the existing mechanical truth:

- `die-free` remains decorative/free,
- `die-consequence` remains MJ/IA-requested or bound.

But their skin also follows the selected visual theme:

- `die-skin-obsidian`,
- `die-skin-bone`,
- `die-skin-orbital`.

This is atmosphere only. It does not change resolution semantics.

### 4. Optional scene illustration draft hook

The backend now exposes a `sceneIllustrationDraftHook` inside the table exposition payload.

This is deliberately prompt-only:

- no image generation dependency,
- no automatic API call,
- no blocking of the game loop,
- no claim that an image exists.

The frontend renders a small optional “Croquis de scène” card with:

- a placeholder,
- a pencil-sketch style preset,
- a copyable prompt.

This prepares a future text-to-image adapter without making the table depend on one.

## Truth boundary

This pass does **not**:

- add or reopen cockpit functionality,
- generate images,
- add a provider configuration UI,
- add automatic visual refresh on every turn,
- change multiplayer mechanics,
- change dice consequence semantics.

It only creates a visual foundation for the player/table surface.
