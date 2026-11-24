# Changelog v293 — Multi-Genre Playtests & Scenario Utilization

Version : **Graphwrite-RPG 0.2.93**

## Added

- Multi-genre structural playtest probe: Investigation/Horror realistic, Fantasy Adventure, Cyberpunk.
- v293 regression contracts for genre specialization, Edge structured-light AI actions, scenario reservoir rotation, French action inference and backstage truth separation.
- Live GM scenario reservoir with contextual/rotating handles and explicit anti-railroad doctrine.
- Genre-specific launch scenario specialization for the minimal automatic-generation path.

## Changed

- `Graphwrite Edge` AI PCs now use the structured action protocol even though the system is `structured_light`.
- Compatibility guard keeps legacy non-reference `structured_light` systems on their historical behavior.
- French freeform action inference covers common investigation/social/action wording.
- Auto-generated scenarios avoid generic vocabulary that contradicted the selected genre.
- Generated prep is surfaced to the live GM as a bounded reservoir instead of a fixed next-beat instruction.

## Validation

- v293: 7 passed.
- v288–v293 directly affected block: 57 passed.
- v277–v293: 173 passed.
- historical supported gate: 102 passed, 1 deselected.
- multi-genre probe: 33 aggregate turns, 0 stalls, `status=ok`.
- real HTTP smoke: OK on Graphwrite-RPG 0.2.93.
