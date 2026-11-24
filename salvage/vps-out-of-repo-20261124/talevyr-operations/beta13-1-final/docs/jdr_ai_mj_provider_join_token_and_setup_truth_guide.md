# JDR — AI MJ provider wiring, join-token preservation, and setup truth guide

## Goal

This pass fixes several table-facing setup truths without reopening the AI cockpit.

The product position is now explicit:

- the normal game is a multiplayer paper-style JDR table,
- the MJ is AI-managed by default,
- PNJ and optional AI player characters are mediated through the MJ experience,
- `/player` is the normal player surface,
- `/play` is preparation / host tooling,
- the cockpit remains frozen and secondary.

## What changed

### 1. Live handoff now preserves the player token

When a live session redirects away from `/play`, it now prefers:

```text
/player?session=<id>&joinCode=<code>
```

instead of losing the join code by redirecting to a bare session URL.

This matters because the join token must remain discoverable even when an AI-MJ session goes directly live.

### 2. Provider list is now play-truthful

The JDR setup provider select now lists only providers wired to the branch-side AI MJ call path:

- Ollama,
- LM Studio,
- llama.cpp server,
- OpenAI-compatible endpoint,
- OpenAI.

Generic LangSuite providers that are not currently implemented in `branch_demo.providers.call_chat_provider` are no longer shown in the JDR play setup catalog.

### 3. OpenAI native chat path is wired

`branch_demo.providers.call_chat_provider` now supports `provider='openai'` through the OpenAI chat-completions compatible path.

It requires the server environment variable declared by the provider contract, normally:

```text
OPENAI_API_KEY
```

If the variable is missing, the failure is explicit instead of silently pretending the provider is wired.

### 4. Setup choices explain their impact

The simple setup now exposes a compact truth summary explaining:

- AI MJ default behavior,
- difference between human players and AI players,
- what staged launch changes,
- whether the current provider/model choice means deterministic fallback or provider-backed AI MJ.

The goal is not to add a new configuration console. It is to prevent ambiguous launch choices.

## Truth boundary

This pass does not:

- add a new cockpit layer,
- add hosted production multiplayer,
- guarantee that a provider endpoint is reachable,
- probe models continuously,
- or make image generation mandatory.

Provider-backed AI MJ is attempted only when both provider and model are configured. If a provider call fails at runtime, the branch remains expected to fall back instead of blocking the table.
