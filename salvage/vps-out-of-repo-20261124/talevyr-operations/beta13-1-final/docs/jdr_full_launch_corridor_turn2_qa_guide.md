# JDR full launch corridor QA — provider to turn 2

This guide records the v271 QA journey for a realistic first session path.

## Tested corridor

1. Validate the provider with `/api/play/provider/validate`.
2. Create a staged AI GM session with `/api/play/bootstrap`:
   - one human player;
   - one AI player;
   - NPCs enabled;
   - random `simpleCharacterProfile`;
   - vote-driven `adversityMode`;
   - live turn streaming enabled;
   - table buffer events enabled.
3. Join the lobby with `/api/play/sessions/{sessionId}/lobby/join`.
4. Vote through the lobby with `/api/play/sessions/{sessionId}/lobby/vote`.
5. Move phases through `/api/play/sessions/{sessionId}/lobby/advance`.
6. Mark the human seat ready with `/api/play/sessions/{sessionId}/lobby/ready`.
7. Run first preparation with `/api/play/sessions/{sessionId}/preparation/tick`.
8. Open `in_play` through `/api/play/sessions/{sessionId}/lobby/advance`.
9. Reach a human turn, letting `/api/play/sessions/{sessionId}/advance-ai` handle automatable actors.
10. Send a roleplay utterance through `/api/play/sessions/{sessionId}/action`.
11. Confirm the same actor remains active, while MJ/PNJ generation, turn computation and table buffer events are emitted.
12. Submit a legal mechanical action selected from `turnLoop.turnOrder[*].legalActionIds`.
13. Resolve pending rolls through `/api/play/sessions/{sessionId}/roll`.
14. Continue AI/skip flow until `turnLoop.round >= 2`.

## Important contract details

- `/api/play/sessions/{sessionId}/lobby/advance` is the phase transition route; there is no separate `/lobby/phase` contract.
- Speech-only roleplay can generate useful table material, but does not consume the active actor turn by itself.
- Table-buffer events are diegetic beats. They buy time for computation, but must not pretend that hidden generation has progressed because of them.
- Provider preparation can legitimately return `blocked_recoverable` when required structured outputs are missing or malformed.
- A QA test must not hardcode a player action id. The runtime owns legal action availability.

## v271 assertions

The v271 automated test asserts that:

- provider validation succeeds;
- staged lobby opens with one human and one AI player;
- votes and ready state are accepted;
- async preparation reaches `done`;
- the session enters `in_play`;
- live turn streaming is enabled;
- roleplay utterance triggers conversation-loop output and turn computation without advancing the actor;
- a table-buffer event appears in table narrative;
- a legal mechanical action can be submitted;
- the table reaches round 2;
- hidden regie remains hidden by default;
- live turn stream events include token chunks.
