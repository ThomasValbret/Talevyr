# Graphwrite-RPG

> Security boundary: this build is local/internal-first. Read `docs/security_runtime_containment_advisory.md` before enabling custom Python, host mutation, Docker exposure, or remote access.

The repository's primary runnable product is **Graphwrite-RPG** (formerly Table Vivante / LangSuite_BrancheRPG), a local-first,
AI-assisted tabletop RPG host and player surface. The older LangGraph visual builder
remains available as a secondary workbench, but it is no longer the default launcher
workflow.

The main JDR workflow is:

1. install the backend in `jdr` mode,
2. create a staged table at `/play`,
3. validate an AI provider when a real model is selected,
4. let players join, vote, prepare characters, and mark themselves ready,
5. hand off the live game to `/table` or `/player`,
6. play through speech, actions, requested rolls, AI turns, and save slots.

Dans Graphwrite-RPG, le mode solo humain est un contrat de premier rang : la table accepte exactement
un joueur humain accompagné d'un ou plusieurs PJ IA, avec le MJ assuré par l'IA.
Le mode multijoueur humain reste disponible.

Le corridor historique v275 vérifie deux rotations complètes avec deux PJ IA : chaque IA
reçoit le dernier texte/action humain et la dernière conséquence narrative
publique, agit à son tour, puis l'initiative revient à l'humain au round 3.


## v296 inter-scene world persistence

**v296 makes scene changes, elapsed game time, places, NPC whereabouts, off-screen fronts, player-caused changes, and optional threads survive beyond the current scene.** The new `world_continuity_runtime_v1` archives each scene, advances a canonical campaign clock, performs bounded background progression, records NPC movements, reconstructs revisited places from canonical location facts and surviving elements, and expires only details explicitly classified as transient. A return to a burned, sealed, compromised, or player-altered location never silently restores its previous state.

The feature adds no model call. It enriches the existing GM prompt only after the first real scene boundary, exposes a safe player projection, and keeps hidden front/NPC movement backstage until it produces an observable consequence. The GM regie includes an authoritative scene-transition control for destination, elapsed minutes, objective, danger, and reason; the live table shows world time, scene sequence, present NPCs, and persistent elements. Run `bash qa/run_v296_inter_scene_campaign.sh`; see `docs/jdr_inter_scene_world_persistence_guide.md`.

## v289 tactical cooperation


**v290 promotes three existing genre families into first-party rule systems instead of inventing new engines.** `Graphwrite Investigation` reuses Investigator D100 with real percentile sheet targets and a clue-forward GM doctrine; `Graphwrite Gothic` reuses the existing hunger d10 family with real attribute+skill pools and explicit Hunger/Humanity capacity; `Graphwrite Edge` promotes the 2d6 family into structured-light consequence-forward play with Fallout/Heat/Supply and cyberpunk/scifi, dark-industrial/steampunk and grim-medieval doctrine variants. The legacy IDs remain available and are not silently migrated. Each reference system now carries a genre GM doctrine (failure, information, conflict, resource pressure, priorities, generation economy) in the same v286 narrative-first GM call, adding zero model calls. Run `python qa/jdr_genre_rule_systems_probe.py`; see `docs/jdr_genre_rule_systems_guide.md`.

**v289 makes cooperation in Graphwrite Adventure mechanically meaningful without adding a tactical sub-agent.** `Assist` grants a bounded short-lived edge to the target's next relevant check; `Protect` grants a narrower defensive edge; successful `Maneuver`/`Sneak` may create favorable position while bad positioning may create a temporary disadvantage. Multiple edges are visible and provenance-carrying but their combined modifier is capped at ±3. Edges are consumed by the next relevant check and expire quickly if unused.

The active edge is folded into the existing v286 GM ruling prompt as situational support, so the GM may accept, adapt or waive it with the rest of the ruling. It never becomes a second authority and adds **zero model calls**. Graphwrite Freeform keeps cooperation fiction-first: no action menu or automatic edge machinery is imposed there. Player/private views expose only the current actor's active edges, and structured AI players see current ally edges in the same action-selection call so `Assist`/`Protect` can be chosen for a concrete tactical reason instead of filler. Run `python qa/jdr_tactical_cooperation_probe.py`; see `docs/jdr_tactical_cooperation_guide.md`.

## v288 twelve-turn playtest adaptation

**v288 adapts Graphwrite Adventure from an instrumented twelve-turn playtest rather than only static contracts.** The pass fixed `roll:false` truth for Move/Assist, multilingual structured AI action choice, clarification bypass for mechanically explicit actions, thematic scenario/cast affinity, monolingual local opening fallback, replacement of bootstrap by provider opening, and Economy turn-accounting so an AI player's decision and the GM narrative beat can both be funded on the upcoming turn. The synthetic playtest reaches twelve turns with equal participation, no stalls, no accidental AI freeform fallback and no no-roll action producing a die. Run `python qa/jdr_ten_turn_playtest_probe.py`.

## v287 rule foundations

**v287 fixes two first-party rule systems before attempting a universal rules framework.** `Graphwrite Adventure` is the structured reference: a d20 roll-high system with a sheet-driven action catalog, explicit action/movement/reaction costs, target policies, bounded situational modifiers and standard difficulty scale. `Graphwrite Freeform` is the fiction-first reference: free declaration is primary, checks are optional 2d6 (`10+` strong, `7–9` mixed, `6-` failure), initiative is optional and the default GM ruling authority is `table_fiat`.

Both compile into the existing runtime kernel and share the same canonical timeline, consequences, beliefs and v286 narrative adjudication boundary. Rules produce **proposals**, not a second authority: the GM may waive or adapt a check according to the active policy, and only the accepted ruling/consequence becomes canonical. Structured action rows now surface sheet modifier source, formula, proposed difficulty, costs and legal targets. Historical d20/d100/d10/d6/2d6 packs remain compatibility systems and are not falsely claimed to have been redesigned to the new reference contract. `python qa/jdr_rule_foundations_probe.py` validates the structural contract with **zero additional model calls**. See `docs/jdr_rule_foundations_guide.md`.

## v286 narrative-first adjudication

**v286 restores the GM as the normal narrative interface between fiction, rules and canon.** The default direct path uses one GM generation that may accept/adapt the current rules suggestion and narrate one public beat; the historical rules-arbiter → narrator → GM chain remains an explicit legacy option. Deterministic exposition is fallback/evidence rather than a second public voice. Economy reserves the GM narrative beat and removes auxiliary generations instead of suppressing narration.


## v285 deterministic outcomes & AI economy

**v285 spends GM generation only where it can still add semantic value.** The runtime now classifies a resolved outcome before calling the GM: `economy` uses the existing deterministic physical/social/reaction exposition whenever mechanics and public consequences are already complete, while still keeping the provider for freeform, searches/investigations and social exchanges where the missing information is semantic. `balanced` also keeps GM enrichment for major outcomes such as failures/mishaps; `rich` keeps GM generation on every resolution. The internal deterministic bridge is never duplicated as a public GM message.

Skipped calls are measured explicitly as `avoidedCalls` and `avoidedTokenCeiling`; the latter is only the configured output ceiling that was not requested, **not** a claim about actual tokens, money, cache savings or provider billing. The generation-cost runtime migrates additively from v1 to v2 without resetting prior campaign usage. Reactions now have a bounded local public exposition, so Economy can resolve them without silence. When a reaction is explicitly to a known `attack`, the existing source actor is recorded on the canonical injury incident; non-attack/failure paths deliberately do not invent a hostile cause. No extra inference call is introduced. Run `python qa/jdr_deterministic_outcome_economy_probe.py`; see `docs/jdr_deterministic_outcomes_ai_economy_guide.md`.


## v284-2 evidence quality, causal episodes & ambivalence

**v284-2 makes durable character evolution depend on the quality of canonical evidence, not merely on event count.** Generic failures remain ordinary failures and never infer an aversion or value change. Structured injury history can support an aversion only when separate incidents identify the same hostile/betraying source; repeated updates of one wound count as one episode. Structured costly support can support an `internalized_debt` only when the canon ties meaningful/high cost to the helper across distinct support episodes. A fulfilled high-cost commitment may move directional trust faster than a trivial one, but same-call GM proposals cannot self-declare a cost bonus for durable psychology.

Relationship evolution now represents sustained two-way oscillation as `ambivalence` when positive and negative trust shifts repeatedly reverse direction and the current relation remains near neutral. This suppresses the misleading state where one character is simultaneously labelled durably loyal and averse to the same person. Later sustained movement in one direction can challenge the ambivalence and consolidate a directional relationship again.

Explicit trusted `developmentSignals` may carry an `episodeKey`; several canonical records describing one underlying episode then count once for consolidation. The new structured evidence synthesizer is deterministic and ignores same-call GM proposal sources. It adds **zero model calls** and explicitly refuses generic-failure psychology inference. Run `python qa/jdr_evolution_evidence_quality_probe.py`; see `docs/jdr_evolution_evidence_quality_guide.md`.

## v284-1 depth of evolution

**v284-1 distinguishes momentary adaptation from durable-but-revisable character change without adding a psychology agent.** v283 remains the current-state layer (injury pressure, active commitments, current conflict, known clues). A new derived `characterEvolutionRuntime` consolidates only repeated canonical evidence across distinct episodes/rounds or a trusted canonical event explicitly marked major/transformative and durable. Directional relationship history can therefore become a consolidated loyalty/aversion while later repair can challenge or retire that adaptation without deleting its evidence history.

Explicit canonical development signals are deliberately narrow (`aversion`, `loyalty`, `internalized_debt`, `value_shift`, `goal_revision`). Goal abandonment/replacement is never inferred from inactivity: it requires explicit canonical evidence, and the original `privateObjective` remains stored for provenance. Same-call GM consequence proposals have development signals stripped before automatic commit, so the model cannot self-certify a personality rewrite. The layer adds **zero model calls** and exposes only the viewing actor's evolution projection. Run `python qa/jdr_depth_of_evolution_probe.py`; see `docs/jdr_depth_of_evolution_guide.md`.


## v283 character development from canonical history

**v283 connects existing character/relationship authoring to the canonical campaign history instead of introducing a second personality system.** The pre-existing directional `relationshipMap`, per-character `relationshipArcSeeds`, `privateObjective`, `socialPosture`, v280 `actorBehaviorRuntime`, v281 temporal beliefs and v282 typed consequences now feed one derived `characterDevelopmentRuntime`. This projection is reconstructible from canon and is not an independent source of truth.

A character keeps its baseline private objective, but current priorities can temporarily move ahead of it when history creates an active commitment, a broken promise, an injury, a relationship conflict or a known clue. Fulfilled/broken commitments can shift the *beneficiary's* directional trust only when that beneficiary could actually observe the transition. Canonical relationship state also influences social posture/mechanical modifiers. Existing relationship arc seeds provide private interpretive questions (`initial_balance`, `stress_test`, `reckoning`) only when canonical relationship evidence makes a phase relevant; the arc itself never rewrites canon.

The layer adds **zero development/reflection model calls**. AI-PC/NPC prompts receive a compact current-development frame in the same existing generation call. Player views expose only the viewer's derived projection. Run `python qa/jdr_character_development_probe.py` for the structural probe. See `docs/jdr_character_development_from_canonical_history_guide.md`.


## v282 canonical consequences & generation-cost control

**v282 turns campaign-significant consequences into typed canonical state while keeping generation optional and bounded.** Seven consequence families are first-class: commitments/promises, possessions/transfers, injuries/healing, discovered clues, relationships/conflicts, NPC status and location accessibility/transformations. They are written into the v281 canonical timeline/fact store with version history and role-scoped visibility; deterministic runtime consequences such as harm, inventory changes and social shifts require no model call.

Generation cost is now an explicit session policy available at launch and from live GM regie. `economy` disables provider-based pre-game enrichment, limits live generation to one allowed call per turn and uses deterministic consequence capture only. `balanced` and `rich` allow larger pre-game/live ceilings and may request respectively up to one or three structured consequence proposals **inside the existing GM response**, never through a second extraction call. A shared proposal may auto-commit only when it supplies exact textual evidence present in the current public GM prose/player action and passes a conservative structural gate; private, scoped, malformed or ungrounded proposals stay pending.

The cost ledger measures provider-call allowances and requested output-token ceilings, not monetary price or exact input-token usage. Switching profile during play changes only future allowances and does not reset already-consumed usage. Custom API policies may independently tune `preGame`, `live` and `canonicalization`. Run `python qa/jdr_consequence_cost_probe.py` for the deterministic structural/cost probe. See `docs/jdr_canonical_consequences_generation_cost_guide.md`.


## v281 canonical timeline, temporal facts & role-scoped beliefs

**v281 makes committed campaign history authoritative without turning lexical/vector retrieval into truth.** Each new session now carries an append-only `canonicalTimeline`, a versioned `canonicalFacts` store and an `actorBeliefRuntime` projection. Facts may be shared or visible only to selected actors. When a fact is superseded privately, only actors who observe the correction update their belief; others legitimately retain their previous knowledge until a later visible event changes it.

Mechanical action resolutions commit compact canonical events and current state facts (scene clocks/status plus relevant actor harm/conditions/progression). Non-mechanical utterances and direct replies are remembered as witnessed events without being promoted to world facts. AI PCs/NPCs receive only a bounded temporal projection of what they could know, while the GM receives a compact authoritative frame. Existing lexical/RAG memory is explicitly labelled as a derived, non-authoritative index when injected into prompts.

The temporal layer adds **zero model calls**. Prompt projections are bounded and omit scene facts already present elsewhere in the prompt. `python qa/jdr_temporal_memory_probe.py` exercises more than one hundred synthetic timeline events, private fact divergence, later public supersession, save/reload, secret redaction and behavior adaptation. Loading a pre-v281 save creates one honest `legacy_snapshot_import` checkpoint instead of inventing an unavailable historical chronology. See `docs/jdr_canonical_timeline_temporal_memory_guide.md`.


## v279 behavioral economy & pacing

**v279 reduces orchestration that was costing model calls without reliably adding play value.** The default clarification path now performs conservative local triage: plainly clear utterances continue with zero clarification calls, plainly unusable references ask for a repeat with zero model calls and no turn spend, and genuinely context-dependent short references use one structured semantic check based only on speaker/shared-visible context. The historical two-stage clarification chain remains available explicitly as `legacy_two_stage`.

Explicitly addressed AI PCs/NPCs now answer directly instead of receiving an automatic GM reaction first. Ambient speech still goes to the GM and no longer fans out to an arbitrary character. Normal mechanical/narrative resolution uses one composite GM generation after deterministic runtime resolution instead of the historical rules-arbiter → narrator → GM three-call chain. `layered_legacy` and `gm_then_responder_legacy` remain available for A/B experiments.

A deterministic probe (`python qa/jdr_behavior_economy_probe.py`) asserts the call economy. In the shipped fixture, a clear addressed exchange is 1 provider call by default versus 4 in legacy mode; a normal GM resolution is 1 versus 3. The full stale opening `scenarioFrame` is no longer repeated in every live GM prompt; current prep is projected compactly. AI-turn auto-progression is deliberately **not** enabled yet because multiple authorized browser clients can race; a server-authoritative automation lease should precede that change. See `docs/jdr_behavioral_economy_and_pacing_guide.md`.


## v278 durable provider effects

The v277 authoritative session boundary remains the mandatory mutation path: mutable session commands require an opaque capability, a unique `X-Command-Id`, and an `X-Expected-Revision`. Public/player projections do not expose join/manager codes. The historical direct-route compatibility path exists only behind the explicit `GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=1` flag and is used by legacy regression tests, not by the default server.

**v278 extends that boundary to the provider calls themselves.** Sync and streaming model calls executed inside an authoritative command now receive deterministic effect slots, prompt/request hashes, durable results, attempt/replay counters and an `applied` revision. A provider response persisted before a process crash is replayed after restart instead of calling the model again. A call interrupted before its response is durably known is explicitly treated as uncertain and may be reissued, while the session command can still commit only once. Handled stream failures followed by a successful sync fallback are replayed as the same failure/fallback path.

The representative v277 corridor for **1 human + 2 distinct AI PCs + AI GM** remains in the release gate, reaching at least round 5 and covering clarification, rolls, stale-revision conflict, concurrency, save and resume. v278 adds crash/replay tests for completed sync responses, interrupted calls, completed streams, prompt-hash mismatch and diagnostic redaction.

For a deterministic local smoke run after the backend starts, use
`python qa/jdr_game_loop_smoke_client.py`.

For the current JDR release gate (compile, current contracts, privacy/runtime
containment, launcher, and real HTTP smoke), use
`PYTHON_BIN=.venv/bin/python bash qa/run_jdr_release_gate.sh`.

## Local launcher / installer-manager

Graphwrite-RPG carries a **real local graphical manager** that can be opened directly from the repository root. v291 makes Graphwrite-RPG the canonical launcher/install naming while retaining the historical LangSuite-named wrappers as byte-compatible migration aliases where legacy QA depends on them. The canonical launcher prefers the installer's `.venv` Python when present and both the native and browser managers expose a **Provider Doctor** action.

- `GraphwriteRPGLauncher.py` / `GraphwriteRPGLauncher.pyw` - canonical cross-platform Tkinter entrypoint
- `GraphwriteRPGLauncher.sh` / `.bat` - canonical Debian/Linux and Windows wrappers
- `Install-GraphwriteRPG.sh` / `.bat` - canonical install wrappers
- `Launch-GraphwriteRPG.sh` / `.bat` - canonical launch wrappers
- `qa/provider_doctor.py` - bounded provider/credential/endpoint diagnostic that never prints secret values
- `LangSuiteLauncher.*` and the historical LangSuite-named platform scripts - retained compatibility aliases during the incremental packaging migration

The JDR installer uses `requirements-jdr.txt` when available, so the table runtime can be installed without the optional LangChain/LangGraph workbench dependency set. `requirements.txt` remains the complete profile for legacy/editor surfaces. Set `GRAPHWRITE_PROVIDER_PROBE=1` during installation to request bounded network probes; otherwise the provider doctor validates contracts and credential environment names without network calls.

Platform-specific local QA scripts remain under:

- `qa/windows/` for PowerShell-backed Windows install / launch / stop / reset / uninstall / shortcuts
- `qa/linux/` for shell-backed Debian/Linux install / launch / stop / reset / uninstall / shortcuts

These are local repo-management surfaces. They do **not** claim MSI/AppImage/Flatpak/systemd-style packaging or broader deployment semantics.

## JDR online group-play groundwork

The JDR branch now also carries a **first real server-facing groundwork** for online player use:

- player registration,
- player login,
- persistent play groups,
- invite-based membership,
- and group-level links to prepared sessions.

This is intentionally a groundwork layer, not a claim of finished hosted multiplayer.
Player-launched session creation, browser-grade auth hardening, and broader hosted deployment remain deferred on purpose.
See `docs/jdr_online_server_group_play_guide.md` for the exact scope and truth.

## JDR AI runtime orchestration groundwork

The JDR branch now also carries a **real first runtime orchestration surface** for table-facing AI roles:

- one LLM can carry several director roles,
- several provider slots can be split **deterministically** instead of blindly,
- the `/play` frontend can configure routing and slot assignment,
- and actor memory retrieval can be enabled **separately** for AI PCs and NPCs.

This is a truthful groundwork layer, not a claim that all PJ/PNJ agents are already fully autonomous.
See `docs/jdr_ai_runtime_orchestration_guide.md` for the exact scope and current limits.

## Product truth

- **Current product core**: local JDR creation, staged lobby, live table, turn loop, and SQLite save snapshots.
- **Real but provider-dependent**: AI-MJ preparation and live narration; selecting a model requires a successful provider probe.
- **Secondary workbench**: LangGraph visual authoring and compile-to-zip.
- **Real and first-class**: compile to a runnable Python zip.
- **Real but bounded**: in-app runtime for proven LangGraph-oriented surfaces.
- **Real but uneven**: runtime-event normalization and run-log truth, with legacy fallback still present for compatibility.
- **Real but not parity surfaces**: LangChain and DeepAgents-related authoring, bridge, wrapper, package, and interoperability flows.
- **Package export/import** moves the editable workspace only. It does **not** freeze-dry runtime DB contents, vector stores, secrets, or hidden environment state.
- Package export/import moves the editable workspace only.
- **Save in app**, **package export/import**, and **compile Python** are different operations and should not be conflated.
- Advanced surfaces remain **trunk-dependent unless a bridge or contract explicitly proves more**.

## Support levels

### Fully supported
- LangGraph visual authoring
- compile to runnable Python zip

### Supported with constraints
- in-app runtime execution on proven LangGraph surfaces
- save/load/session persistence
- runtime-event truth where normalized runtime payloads are present, with legacy fallback retained

### Compile-only / package-only / bridge-backed
- portions of LangChain-oriented support
- portions of DeepAgents-oriented support
- artifact wrapper/interoperability flows that compile or package honestly but are not peer native runtimes

### Experimental or advanced
- bounded rail starters and some bridge-heavy surfaces
- authoring flows that remain valuable in the editor but should not be marketed as equivalent execution families

## What this repository is for

Use LangSuite when you want to:
- visually author a LangGraph workflow,
- inspect graph structure, state, and runtime logs,
- save and reopen project trees in the app,
- export a portable workspace package,
- compile a runnable Python project from the current graph.

Do **not** treat the repository as claiming blanket runtime parity across LangGraph, LangChain, DeepAgents, embedded-native, wrappers, and bridge paths.

## System architecture

### UI/UX decisions
- **Frontend framework**: React 18 with Vite.
- **Canvas**: `@xyflow/react` (React Flow v12).
- **State management**: Zustand.
- **Styling**: Tailwind CSS.
- **Main surfaces**:
  - `App.tsx`: canvas and empty-state guidance.
  - `Toolbar.tsx`: save/package/compile controls and mode framing.
  - `RunPanel.tsx`: runtime readiness, logs, state, pause/resume.
  - `ProjectManager.tsx`: saved-in-app project tree.
  - `CapabilityInspectorSection.tsx`: support/runtime/product truth per node.

### Backend/runtime
- **Backend**: FastAPI.
- **Compiler**: Jinja-based Python export generation.
- **Persistence**: SQLite-backed project/session management.
- **Runtime truth**: normalized runtime projections plus legacy fallback handling.
- **Collaboration**: WebSocket-based synchronization.

## Reproducible frontend build path

The repository carries one explicit frontend verification path:

- `python qa/repro_frontend_build.py` installs frontend dependencies when needed, runs the canonical frontend verification script, and checks that both the frontend build and backend-served static bundle can be regenerated.
- `python qa/repro_frontend_build.py --dry-run` prints the steps without executing them.
- `npm run verify` (from `client/`) runs the TypeScript build and then syncs the frontend bundle for backend serving.

## Local and cloud model compatibility notes

- The generated runtime is cross-platform Python/Node code and is designed to run on Linux and Windows without OS-specific path assumptions in the core compile/runtime path.
- Table-facing providers currently wired by the JDR runtime include `ollama`, `ollama_cloud`, `openai`, `openai_compat`, `lm_studio`, and `llama_cpp`.
- `ollama` means a local Ollama API at `http://127.0.0.1:11434`; it can also run Ollama cloud-backed `*-cloud` models when the local Ollama client is signed in.
- `ollama_cloud` means the **direct Ollama Cloud API** at `https://ollama.com/api`; it requires the `OLLAMA_API_KEY` environment variable and sends it as a Bearer token. The runtime keeps this endpoint distinct from local Ollama and correctly accepts either host-style or `/api`-suffixed Ollama bases without duplicating `/api`.
- `openai_compat` is for generic OpenAI-compatible servers; `lm_studio` and `llama_cpp` are local OpenAI-compatible convenience profiles. Typical bases are `http://127.0.0.1:1234/v1` and `http://127.0.0.1:8080/v1`.
- Local OpenAI-compatible providers may use placeholder API-key values when their server accepts them; direct cloud providers require their real configured credential environment.
- Run `python qa/provider_doctor.py` for bounded connectivity/credential truth, or add `--no-network` to inspect configuration only. A successful model-list probe is not claimed to be a successful generation.

- `docs/jdr_rules_systems_and_actor_taxonomy_guide.md`
## JDR runtime rules kernel

The JDR branch now also carries a **canonical runtime rules kernel**.

This is a stability layer between:

- rich sheets and rules families,
- and the live round / initiative engine.

It stores:

- `runtimeRulesKernel`
- `actorRuntimeState`

so future rules additions can compile into canonical budgets, tracks, statuses, actions, and effects instead of hard-coding new runtime branches each time.


## Runtime turn flow

The JDR branch now distinguishes between rich sheets, canonical runtime projection, and a live `runtimeTurnState` for action budgets, reaction windows, and round advance.


## JDR scene flow modes

The JDR branch now distinguishes between **free scenes**, **structured pressure scenes**, and **round-strict scenes**. Most play should stay in free textual/vocal exchange; stricter sequencing is now a local mode rather than the universal default.
