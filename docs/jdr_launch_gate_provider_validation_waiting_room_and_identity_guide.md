# Table Vivante launch gate, provider validation, waiting-room lock, and identity guide

## Goal

This pass makes the normal launch flow explicit:

1. **Generation / setup**
2. **Waiting room**
3. **Player table**

The AI GM is the default. OpenAI is not mandatory; the selected provider can be Ollama, LM Studio, llama.cpp, an OpenAI-compatible endpoint, or OpenAI. What matters is not the provider brand. What matters is that the chosen provider/model has answered one first bounded AI GM request before players can join a newly created table.

## What changed

### 1. Provider validation gate

The setup surface now has a `Valider le provider MJ IA` button.

The button calls:

- `POST /api/play/provider/validate`

The backend sends one bounded AI GM probe through the selected provider/model. If it receives a non-empty answer, it returns a validation token. Launch then carries:

- `providerValidationToken`
- `providerValidationOk`

When `gmMode = ai_gm` and a model is configured, `/api/play/bootstrap` refuses launch unless the validation token matches the selected provider/model/base URL/API env.

This deliberately does **not** make OpenAI mandatory.

### 2. Create button readiness

The `Créer la partie` button stays locked until:

- the provider is validated;
- required setup choices are present, or delegated to players by checkbox.

The button becomes visually highlighted only when the launch is actually ready.

### 3. Player-delegated choices

The setup now exposes explicit “choix par les joueurs” checkboxes for major categories:

- world;
- ruleset;
- table style / ambiance;
- team profile;
- party knowledge;
- personal history mode.

Delegated categories can be voted in the waiting room. Non-delegated categories must be selected by the creator before launch.

### 4. Launch lock

After `Créer la partie`, the setup studio is hidden and locked.

The creator is not left with launch-time controls such as provider, NPC count, theme, or creation options under their elbow after launch. The session moves to a waiting-room surface.

### 5. Waiting-room chat

The lobby now carries a bounded `chat` array.

New endpoint:

- `POST /api/play/sessions/{session_id}/lobby/chat`

Both host-side waiting room and player portal can post/read chat messages.

### 6. Table Vivante identity

User-facing labels now use **Table Vivante** instead of LangSuite/JDR demo wording.

LangSuite remains an underlying technical substrate, but it should not appear unexpectedly in the normal player/creator flow.

## Truth boundary

This pass does not turn the product into a production-hosted multiplayer platform.

It provides:

- provider validation before AI GM launch;
- explicit setup → waiting room → table flow;
- player-delegated votes;
- simple lobby chat;
- stronger user-facing identity.

Browser visual QA is still needed.
