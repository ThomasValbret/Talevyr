# Graphwrite-RPG v288 — Ten-Turn Playtest Adaptation

## Purpose

v288 is a playtest-led pass. It runs a representative Graphwrite Adventure table for twelve actor turns and changes only defects that become visible in actual turn flow: rule-contract truth, opening coherence, AI participation, clarification friction and generation-budget attribution.

## Main changes

- `Move`, `Assist` and other `roll: false` actions now genuinely resolve without an automatic die roll.
- Structured AI PCs/NPCs receive the active legal action catalogue, costs, rule hints and known target ids in their existing decision call.
- Structured AI output uses `ACTION / TARGET / TEXT`; French action prose no longer depends on English keyword inference.
- Explicit nonsemantic structured actions bypass semantic clarification because the action/target contract already carries the needed intent. Semantic actions still keep the clarification path when needed.
- Reference rules + an explicitly selected world now auto-select a thematically compatible scenario/cast when those are omitted. Explicit user selections always win.
- The French economy opening fallback no longer surfaces untranslated English seed prose or generic internal front placeholders.
- A provider-enriched opening now replaces the bootstrap opening already visible in history and refreshes the location memory baseline instead of becoming an invisible side object or a duplicate opening.
- Live generation accounting can charge a pre-action AI decision to the upcoming turn. This preserves the Economy profile's reserved GM narrative slot without incorrectly denying the AI player's own decision call.
- The v288 release signal includes a reproducible twelve-turn structural playtest.

## Playtest result

The final synthetic scripted-provider run reaches 12 actor turns / 3 complete initiative rounds and advances into round 4:

- human: 3 turns;
- Bram: 3 turns;
- Sable: 3 turns;
- one NPC: 3 turns;
- stalls: 0;
- unintended AI `freeform`: 0;
- distinct AI-player actions: `assist`, `attack`, `protect`, `search`, `sneak`, `study`;
- no-roll actions that rolled: 0;
- GM narrative calls: 12;
- structured actor decision calls: 9;
- clarification calls in this explicit-action corridor: 0.

This is a structural playtest with a scripted provider. It is not a claim about real-model narrative quality or game balance.
