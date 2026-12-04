# Lot 54 — création et publication
Base: 86be0873 (PR53 merged). One cumulative PR; no deployment or paid calls.

- Exact procedural preview stored server-side with author identity. Publishing a preview does not call generation again. Draft packs and sealed world packs use immutable content-derived IDs.
- World-only workshop uses the existing preparation graph and explicit world_foundry / creative_critique funding. Internal bootstrap still has a technical session, initial placeholder character and procedural scenario shell; they are not published or playable through the beta workshop.
- Accepted world publication verifies the displayed version and the committed world checkpoint. Reuse verifies the document digest and canon fingerprint; does not re-run world foundry/critique.
- Beta creation exposes component-specific pack choices, deterministic random choices, world and rule votes, activity, continuity, seed, complexity, desired duration and interaction mode. Character parameter governance beyond existing character modes is not expanded in this lot.
- Explicit preparation advances one eligible checkpoint per request; opening does not silently execute outstanding work. Vote requires existing lobby completion rules; biography proposals are seat-bound and funded.
- Limitations: no creative qualification with a live provider, no new custom rules editor, no arbitrary scenario/cast voting, no interactive multi-turn canon editing after seal. Published version selection is explicit. Duration is a planning target, not a guarantee of play time. CI is the qualification gate; review compatibility and beta browser flow.
