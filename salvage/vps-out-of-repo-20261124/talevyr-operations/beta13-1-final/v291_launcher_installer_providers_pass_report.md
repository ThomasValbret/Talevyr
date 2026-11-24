# v291 — Launcher / installer / providers transitional pass

## Verdict

v291 makes Graphwrite-RPG's local operations surface coherent with the renamed product and adds a first-class direct Ollama Cloud provider without conflating it with local Ollama. The JDR runtime now has a minimal dependency profile, canonical Graphwrite launch/install wrappers, a provider doctor shared by launcher/installer workflows, and deterministic tests for direct Ollama Cloud sync/stream/auth behavior.

The pass is intentionally transitional: it does not redesign the provider gateway or remove legacy LangSuite wrappers. Compatibility aliases remain while Graphwrite-RPG becomes the canonical entry point.

## Baseline

Source package: Graphwrite-RPG v290 (`0.2.90`).

Target: Graphwrite-RPG `0.2.91`.

## 1. Launcher audit and changes

Observed before v291:

- root Graphwrite launcher aliases existed, but the native manager still orchestrated primarily LangSuite-named platform scripts;
- `.venv` created by the installer was not consistently the first Python selected by every canonical wrapper;
- native and browser-manager surfaces had no common provider diagnostic action;
- old script filenames are still asserted by historical QA and therefore cannot be deleted or silently rewritten during this pass.

Changes:

- Graphwrite-RPG wrappers are canonical for root install/launch/manager entry;
- canonical launcher prefers the local `.venv` interpreter;
- native Tkinter manager invokes Graphwrite-named platform wrappers for primary operations;
- browser manager receives Provider Doctor while retaining legacy platform command compatibility where old QA treats those command strings as contract;
- historical root/platform wrappers that must remain byte-compatible are preserved.

## 2. Installer audit and changes

The JDR runtime imports/starts without LangChain/LangGraph. v291 therefore adds `requirements-jdr.txt` and makes it the default JDR dependency profile.

Full/editor mode continues to use `requirements.txt`.

Both Linux and Windows installers now:

- require Python >= 3.11, aligned with `pyproject.toml`;
- identify Graphwrite-RPG in operator-facing messages;
- choose the minimal JDR requirements when available;
- run Provider Doctor non-fatally after dependencies;
- perform no provider network probe by default;
- allow opt-in bounded connectivity probing with `GRAPHWRITE_PROVIDER_PROBE=1`.

The canonical Linux installer dry-run completed successfully and reported `JDR minimal · requirements-jdr.txt`.

## 3. Provider architecture

### Ollama local

`ollama` remains the local route with base `http://127.0.0.1:11434` and no direct API-key requirement.

### Ollama Cloud direct

New provider: `ollama_cloud`.

Contract:

```text
adapter: ollama_http
kind: cloud_native
base: https://ollama.com/api
key env: OLLAMA_API_KEY
auth: Bearer
```

The URL builder supports bases with or without `/api` and therefore avoids accidental `/api/api/chat` paths.

Both sync and streaming calls use the direct endpoint and Bearer header. Missing credentials fail before network access.

Provider validation follows the same cloud route and authentication contract.

Provider selection in the UI resets base/key defaults on change, preventing a previously selected local Ollama base from persisting after switching to Ollama Cloud.

## 4. Provider Doctor

`qa/provider_doctor.py` exposes a safe provider truth surface usable standalone and through both manager UIs.

States include:

```text
configured_unprobed
blocked_missing_api_key
reachable
unreachable
```

No secret values are printed.

In the v291 environment:

```text
Ollama local: endpoint configured; no local server/CLI available
Ollama Cloud direct: blocked_missing_api_key
OpenAI: blocked_missing_api_key
```

No `OLLAMA_API_KEY` was present, so no live authenticated Ollama Cloud generation is claimed.

## 5. Official Ollama truth used

Checked 2026-08-10 against official Ollama Authentication/API/Cloud documentation:

- local API base: `http://localhost:11434/api`;
- direct cloud API base: `https://ollama.com/api`;
- direct cloud API requires an API key and Bearer authentication;
- a locally signed-in Ollama client can run cloud-backed models while callers continue to use the local API.

v291 deliberately models these as two distinct Graphwrite provider routes.

## 6. Validation

### New v291 contracts

```text
14 passed
```

They cover:

- provider contract truth;
- sync direct-cloud URL/auth;
- streaming direct-cloud URL/auth;
- missing-key failure before network;
- provider validation through direct cloud;
- provider-doctor secret redaction;
- model-list `/api/tags` direct-cloud probe;
- canonical wrappers;
- browser-manager Provider Doctor;
- provider switching defaults;
- minimal JDR requirements;
- import/start without LangChain/LangGraph;
- installer/provider-doctor integration.

### Modern product contracts

```text
v277 → v291
158 passed
```

### Real HTTP smoke

```text
API Graphwrite-RPG 0.2.91
status       ok
turns        5
sceneStatus  resolved
progress     4 / 4
save         ok
```

### Installer / syntax

- canonical Linux JDR installer dry-run: successful;
- Python compile: successful;
- `/play` JavaScript syntax: successful;
- Linux shell syntax: successful.

Windows PowerShell execution was not available in this Linux environment; Windows wrapper/installer contracts are statically covered by v291 tests.

### Historical baseline anomaly

The historical batch has 102 supported passing assertions plus one explicitly quarantined stale v271 corridor assertion:

```text
test_v271_full_provider_lobby_generation_turn_corridor_reaches_round_two
```

can stop its bounded `_advance_until_human_turn` helper on an NPC. The same test fails identically on the untouched v290 package. This is therefore classified as baseline v271 behavior/flakiness, not a v291 launcher/provider regression. Initiative was deliberately left untouched.

Additional old tests that mutate sessions without the v277 command/capability boundary remain obsolete contracts; v291 does not reopen those security boundaries.

## 7. Scope deliberately deferred

v291 does not:

- claim a live Ollama Cloud generation without credentials;
- install the Ollama CLI automatically;
- replace Ollama's own signin flow;
- remove LangSuite compatibility scripts;
- redesign all workbench provider adapters;
- introduce automatic secret storage;
- claim native Windows execution from a Linux QA environment.

## 8. Release assessment

The launcher/install/provider path is materially more coherent and truthful. Direct Ollama Cloud is now a first-class JDR provider with an endpoint/auth contract distinct from local Ollama, the table runtime has a lean install profile, and provider configuration can be diagnosed before a game is launched.

## 9. Exact delta against v290

Before packaging cleanup, comparison by file hash against the untouched v290 archive gives:

```text
16 files added
16 files modified
0 files deleted
```

The pass is additive with respect to provider/launcher capability. Legacy wrapper files that form part of older compatibility contracts are retained.

## 10. Additional launcher/provider regression batch

A compatibility-oriented launcher/provider batch covering historical provider contracts, installer integration, root/browser/native launchers and v291 contracts completed as:

```text
69 passed
2 deselected
```

The two explicit deselections are pre-existing historical assertions:

- a v95 stop-script textual expectation already failing on untouched v290;
- a v264 session mutation that intentionally omits the v277 authoritative command/capability headers.

Neither security nor runtime behavior was weakened to satisfy them.
