# JDR online server / group-play guide

This document describes the **first real server-facing groundwork** added for online player access.

It is intentionally narrow.
It does **not** claim that LangSuite JDR already ships a full internet-ready SaaS stack.
It does **not** claim hardened production auth.
It does **not** claim that players can already launch live sessions from the browser without manager oversight.

What it does provide is a truthful starting layer for:

- player registration,
- player login,
- player identity persistence,
- group creation,
- group membership via invite codes,
- and group-level linking of prepared play sessions.

## Why this layer exists

Until now, the branch already had:

- session bootstrap,
- join codes,
- staged lobby flow,
- table sync,
- manager code control,
- private player views,
- and structured character/governance pressure.

That was enough for a **local or manager-driven table**.

It was not yet enough for a more explicit **internet-facing player portal** where people:

- sign up,
- identify themselves across multiple sessions,
- gather into recurring groups,
- and later receive stronger rights around launch, scheduling, or campaign continuity.

This pass therefore adds a small but real server-layer substrate rather than pretending that session join codes alone are already a full online-play platform.

## What is implemented now

### 1. Local file-backed player account registry

The server instance now maintains a small persisted state file, alongside the rest of the branch demo local storage.

It stores:

- server settings,
- player accounts,
- play groups,
- group invites,
- and linked session references.

Passwords are not stored in plaintext.
A per-account salt plus SHA-256 hash is used.

This remains a **light local persistence layer**, not a claim of enterprise-grade auth.

### 2. Player registration and login

The new server surfaces support:

- self-registration when allowed,
- login by username or email,
- token-based player session memory in the running backend process,
- logout,
- and a small `/me` profile endpoint.

The resulting player token is currently a backend-memory session token.
That is enough for the current branch to support multi-user identity during the life of the backend process, but it is **not yet** a browser-cookie/session-store hardening pass.

### 3. Play groups

Players can now create persistent groups.

A group currently stores:

- owner,
- membership rows,
- invite codes,
- group policy,
- and linked session references.

This is the first concrete answer to the need for **internet-facing recurring player circles**, rather than treating each session as an isolated join-code event.

### 4. Invite-based membership

A group owner (and later potentially managers, depending on policy) can issue invite codes.

Another registered player can redeem a code and join the group.

This keeps the first implementation simple and deterministic while still supporting real multi-user grouping.

### 5. Group session linking

A group can now link an already-created play session.

This is not the same as letting any player launch sessions.
It is deliberately more modest:

- the session must already exist,
- the group stores a reference to it,
- the link records who linked it,
- and the record explicitly states that launch authority remains manager-only.

This gives the branch a truthful bridge toward future group dashboards without claiming that player-driven launch is already solved.

## What is intentionally deferred

The following remain **explicitly deferred** in this pass:

- player-launched live session creation from the browser,
- permission-backed launch workflow across multiple users,
- password reset,
- email verification,
- browser cookie/session hardening,
- role escalation UI,
- scheduling/calendar surfaces,
- public group discovery,
- production-grade multi-process session storage,
- and hardened anti-abuse/security controls.

That is deliberate.
This pass lays foundations instead of faking a mature hosted product.

## Current server settings

The server instance now exposes settings that can be changed through the existing play-admin authority:

- `allowSelfRegistration`
- `allowGroupCreation`
- `allowInviteRedemption`
- `allowPlayerSessionLaunch`
- `allowPlayerSessionLinking`

Important nuance:

- `allowPlayerSessionLaunch` exists now as a **truthful future-facing capability flag**,
- but it is still `false` by default,
- and the rest of the runtime still treats actual launch authority as deferred / manager-centric.

In other words, the system now has a place to represent that decision without pretending the whole feature already exists.

## API surfaces added in this pass

### Public / low-friction server status

- `GET /api/play/server/status`

Returns:

- mode,
- current capability flags,
- current counts,
- and the explicitly deferred items.

### Admin-controlled server settings

- `POST /api/play/server/admin/settings`

Requires the existing play admin token and patches the server-instance settings listed above.

### Player identity surfaces

- `POST /api/play/server/register`
- `POST /api/play/server/login`
- `POST /api/play/server/logout`
- `POST /api/play/server/me`

### Group surfaces

- `POST /api/play/server/groups`
- `POST /api/play/server/groups/list`
- `POST /api/play/server/groups/{group_id}`
- `POST /api/play/server/groups/{group_id}/invites`
- `POST /api/play/server/group-invites/redeem`
- `POST /api/play/server/groups/{group_id}/sessions`

## Relationship with the existing staged lobby

The existing staged-lobby flow remains the real session-level multiplayer mechanism.

This new server layer sits **above** it.

A useful way to think about it is:

- **server instance** = recurring human identities and recurring groups,
- **group** = social container for a campaign circle,
- **play session** = concrete scenario/runtime state,
- **lobby** = per-session staging and parameter negotiation,
- **manager code** = session-local authority for the concrete run.

That distinction matters because a long-lived group is not the same thing as the authority to launch or govern a specific session.

## Security / truth note

This pass improves structure, not security maturity.

The current server layer is suitable for:

- repository-constrained development,
- local/VPS prototyping,
- and future UI/API extension.

It is **not yet** a claim of production-ready authentication or internet-hardening.

## Suggested next step later

The most natural continuation would be:

1. a group dashboard / player portal UI,
2. durable cookie-backed account sessions,
3. explicit group roles (`owner`, `manager`, `member`),
4. session launch rights derived from those roles,
5. and group-aware session creation / scheduling.

That next step can now be built on top of a real persisted account/group layer instead of starting from scratch.
