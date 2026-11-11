# Graphwrite-RPG v289 — Tactical Cooperation, Position & Advantage

## Objective

Make `Assist`, `Protect`, positioning and advantages/disadvantages mechanically meaningful in **Graphwrite Adventure**, while preserving the narrative-first GM authority introduced in v286 and the low-generative-cost doctrine developed since v279.

## Baseline inspected

The v288 playtest already proved that structured AI actors could select `assist`, `protect`, `maneuver`, `sneak`, etc., but their downstream mechanical value was thin. The runtime already had action costs, legality, targets, reaction budgets and an unused/general `modify_roll` effect vocabulary. v289 therefore reuses the existing rule/runtime kernel rather than adding a second combat engine.

## Implemented model

A new deterministic `tactical_cooperation_v1` store records short-lived `edges` by actor. An edge includes source actor/action, target, label, signed modifier, applicable action kinds, creation round, expiry and consumption state.

### Assist

A resolved Adventure `Assist` creates `assisted +2` for the target's next relevant check. The action itself remains `roll:false`; the GM may still demand a check if the fiction makes helping uncertain.

### Protect

A resolved `Protect` creates a defensive edge for the target. It applies to `defend`/`resist`, not to attacks or unrelated checks. This avoids turning Protect into a generic +2 buff.

### Position

`Maneuver` and `Sneak` can create positional edges. Clean success is normally +2, mixed +1; bad position can create -1/-2. The edge remains short-lived rather than permanently altering a character sheet.

### Stacking

Raw edge evidence is retained, but the applied situational modifier is capped at ±3. This preserves multi-character cooperation while preventing unbounded stacking.

## GM authority

The edge is not a second source of truth. The current GM call receives the edge/proposed edge as part of the same v286 ruling context. The GM can accept, adapt or waive the current ruling. If a `table_fiat` ruling waives the check, an existing edge is not consumed just because a roll was initially proposed.

## AI participation

The v288 structured AI prompt now includes current tactical edges for the acting character and visible existing edges on allies. It also explains the tactical meaning of Assist/Protect/position in one compact line. No new planner or tactical model call is introduced.

## Verification

- v289 dedicated: 9/9 passed.
- v277→v289 selected modern block: 134/134 passed.
- supported historical/security/privacy block: 103/103 passed.
- v288 twelve-turn playtest remains green (12 turns, no stalls, equal 3/3/3/3 participation, no accidental freeform actions, no no-roll actions rolling dice).
- v279, v286, v287 and v289 focused probes pass; broader probes through v287 were replayed successfully before the outer harness timeout reached the v288 probe, which was then run separately and passed.
- Tactical probe: Assist +2 changes an 11 to 13, then is consumed; position +2 affects next attack; Protect does not buff attack but does buff Resist; three +2 assists preserve raw +6 evidence but apply capped +3; bad maneuver creates -2 disadvantage; zero tactical model calls.

## Non-goals

v289 does not add grids, ranges, facing, zones of control, flanking geometry, full cover simulation, opportunity attacks, or a tactical AI planner. These may be justified later by an actual dungeon/roguelike play mode, but are not needed to make cooperation meaningful now.
