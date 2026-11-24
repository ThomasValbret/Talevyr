# Graphwrite-RPG v291 — Launcher, installer and provider guide

## 1. Canonical local entry points

### Linux / Debian

```bash
bash Install-GraphwriteRPG.sh
bash Launch-GraphwriteRPG.sh
./GraphwriteRPGLauncher.sh
```

For a backend-only JDR install, the canonical wrappers route to the proven platform scripts with the JDR surface profile. The launcher prefers `.venv/bin/python` when the installer created it.

### Windows

Canonical wrappers are provided as:

```text
Install-GraphwriteRPG.bat
Launch-GraphwriteRPG.bat
GraphwriteRPGLauncher.bat
```

The underlying PowerShell scripts are also available in `qa/windows/`.

Historical LangSuite-named wrappers remain compatibility aliases during the packaging migration.

## 2. Installation profiles

### JDR minimal

The JDR profile installs `requirements-jdr.txt`:

```text
fastapi
uvicorn[standard]
jinja2
pydantic
websockets
```

The table runtime does not require LangChain/LangGraph to import and start. This is intentionally separate from the old workbench dependency surface.

### Full/editor

The complete historical/editor profile continues to install `requirements.txt`.

The installer falls back to `requirements.txt` if a redistributed package lacks `requirements-jdr.txt`, preserving compatibility with older packaging fixtures.

## 3. Provider Doctor

Run:

```bash
python qa/provider_doctor.py
```

Configuration-only mode:

```bash
python qa/provider_doctor.py --no-network
```

Specific providers:

```bash
python qa/provider_doctor.py --provider ollama --provider ollama_cloud
```

The doctor reports:

- provider contract;
- endpoint;
- required credential environment name;
- missing credential state;
- optionally, a bounded model-list connectivity probe.

It never prints secret values. A successful model-list probe means only that the bounded provider endpoint was reachable; it does not claim that a generation succeeded.

Installers run the doctor in non-network mode by default. Set:

```bash
GRAPHWRITE_PROVIDER_PROBE=1
```

before installation to request bounded connectivity checks where credentials/configuration allow them.

## 4. Ollama: two intentionally different routes

### Local Ollama / local signed-in cloud

Provider:

```text
ollama
```

Default base:

```text
http://127.0.0.1:11434
```

This route talks to the local Ollama server. A local Ollama installation that has been signed in can also run Ollama cloud-backed `*-cloud` models while Graphwrite-RPG continues to talk to localhost.

### Direct Ollama Cloud API

Provider:

```text
ollama_cloud
```

Default base:

```text
https://ollama.com/api
```

Credential:

```text
OLLAMA_API_KEY
```

Graphwrite-RPG sends the key using an HTTP Bearer authorization header. Sync and stream chat calls both use the same direct cloud route.

The URL helper accepts either:

```text
https://ollama.com
```

or:

```text
https://ollama.com/api
```

without generating `/api/api/chat`.

Changing the provider in `/play` resets the endpoint and API-key environment defaults to the newly selected provider, so a local Ollama URL cannot silently remain attached to direct Ollama Cloud.

## 5. Other table providers

The table-facing runtime currently recognizes:

```text
ollama
ollama_cloud
openai
openai_compat
lm_studio
llama_cpp
```

`lm_studio`, `llama_cpp`, and generic `openai_compat` remain OpenAI-compatible adapter paths with explicit base URLs. Provider readiness is capability/credential driven rather than inferred from a marketing label.

## 6. Security and secret handling

- Provider Doctor prints credential **environment names**, never values.
- `ollama_cloud` fails before attempting HTTP when its required key is absent.
- Direct cloud headers are built only at call time.
- Provider contracts store no secret value.
- Launcher/installer logs must not serialize environment secrets.

## 7. v291 validation truth

Executed successfully in the v291 build environment:

- v291 contracts: 14/14;
- v277–v291 modern contracts: 158/158;
- Python compile checks;
- JavaScript syntax check for the `/play` bundle;
- Linux shell syntax checks;
- canonical installer dry-run in JDR-minimal mode;
- provider doctor configuration truth;
- real uvicorn HTTP JDR smoke: 5 turns, resolved scene, save successful, API `0.2.91`.

The environment did **not** contain `OLLAMA_API_KEY` or the Ollama CLI. Live authenticated Ollama Cloud generation is therefore not claimed. Direct-cloud request construction and responses are exercised by deterministic HTTP mocks, including streaming and validation paths.

The old v271 randomized corridor assertion fails on both the v291 candidate and an untouched v290 baseline because its bounded helper can stop on an automatable NPC instead of the human. The test remains in the repository for diagnosis but is explicitly deselected by the release gate; newer authoritative HTTP and multi-turn gates provide the release proof. Initiative was not modified to make the legacy assertion pass.

## 8. Reference documentation checked for Ollama Cloud

The v291 endpoint/auth model was checked on 2026-08-10 against Ollama's official Authentication, API introduction, and Cloud documentation. Those documents distinguish local `localhost:11434/api` access from direct `https://ollama.com/api` access and require an API key for the direct cloud API.

## 9. Compatibility note for old QA

Some very old QA modules predate authoritative commands and still mutate a play session without `X-Command-Id`/capability headers. Those tests are not a valid reason to reopen the v277 boundary. The v291 compatibility regression batch therefore distinguishes retained launcher/provider contracts from obsolete mutation assumptions instead of treating all historical assertions as current API contracts.
