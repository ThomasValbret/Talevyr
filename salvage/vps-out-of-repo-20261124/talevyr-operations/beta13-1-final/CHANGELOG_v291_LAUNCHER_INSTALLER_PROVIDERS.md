# Changelog v291 — Launcher, Installer & Providers

Version: **Graphwrite-RPG 0.2.91**

## Added

- Direct `ollama_cloud` provider contract, distinct from local Ollama.
  - default base: `https://ollama.com/api`
  - credential env: `OLLAMA_API_KEY`
  - Bearer authentication for direct cloud calls
  - sync and streaming `/api/chat` support
- `qa/provider_doctor.py` for bounded provider configuration/connectivity diagnostics without secret disclosure.
- Canonical Graphwrite-RPG install/launch/stop wrappers for Linux and Windows.
- `requirements-jdr.txt` minimal backend profile for the JDR runtime without the optional LangChain/LangGraph workbench dependency set.
- Provider Doctor entry points in the Tkinter launcher and browser-manager fallback.
- v291 provider/launcher/installer contract tests.

## Changed

- Canonical Graphwrite-RPG launcher prefers the installer's `.venv` Python when available.
- JDR installer selects `requirements-jdr.txt`; full/editor installs keep `requirements.txt`.
- Linux and Windows installers run a non-fatal provider contract doctor after dependency setup; network probing is opt-in through `GRAPHWRITE_PROVIDER_PROBE=1`.
- Provider selection now resets endpoint/key-env defaults when changing provider, preventing a local Ollama base from leaking into `ollama_cloud` configuration.
- Ollama URL building accepts host-style and `/api`-suffixed bases without producing duplicate `/api/api` paths.
- Ollama Cloud is classified as a cloud API for readiness/budget/capability policy instead of as a local runtime.
- README and release gate now document/verify v291 behavior.

## Compatibility

- Historical `LangSuiteLauncher.*` and platform scripts remain compatibility paths.
- Old launcher wrappers that are asserted byte-for-byte by legacy QA were restored unchanged.
- Local Ollama remains distinct from direct Ollama Cloud. A locally signed-in Ollama client may still execute `*-cloud` models through localhost; direct cloud API access uses the `ollama_cloud` provider.

## Truth / limitations

- The build environment used for v291 had no `OLLAMA_API_KEY` and no Ollama CLI. Therefore v291 validates direct-cloud URL/header construction, missing-key behavior, streaming/sync routing, provider validation, provider-doctor behavior, and HTTP mocks, but does **not** claim a live authenticated Ollama Cloud generation.
- Windows PowerShell scripts are statically covered by tests, but PowerShell was not installed in the Linux build environment, so no native Windows execution is claimed.
