# JDR — shared frontend free dice guide

This pass makes public free dice feel more like a real table: players can toss visible dice in the frontend, and those tosses are now shared across connected table clients as visual table events.

## What is real

- free public dice are still thrown and animated in the frontend;
- the table portal now shares those free tosses through table sync;
- other connected clients can see recent free tosses appear as visible table events;
- these shared tosses stay **visual-only** unless a later binding explicitly consumes a matching roll for a real request.

## What did not change

- a free toss still does **not** become mechanically valid by itself;
- backend authority still decides whether a visible roll is consumed for a request;
- the player-facing tray remains paper-first rather than becoming a control cockpit.

## Why this matters

A real table often has players idly tossing dice even before the MJ formally asks for one. Sharing those tosses across clients improves the social feel of the table without weakening runtime discipline.

## Data exposed

`tableSync.recentFreeRolls` now carries recent shared free tosses with:

- seat identity
- optional actor identity
- formula
- visible faces
- total
- visual-only flag

## Design rule

Shared free dice are **table gestures first**.
They may become mechanically relevant later through binding, but they are never auto-authoritative merely because they were seen.
