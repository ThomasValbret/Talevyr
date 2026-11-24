# Assisted player declaration guide

This pass adds an **optional** assisted declaration layer to the `/table` player portal.

It does **not** replace free text.
It exists so a table can reduce ambiguity when desired, especially with **local LLMs**.

## Principles

- Free text remains the primary path.
- The assisted layer is **activable per player seat** from the player portal.
- Addressing a character does **not** make the line private by default.
- Mechanical targeting remains separate from public speech.
- The feature is a light declaration envelope, not a CRPG action menu.

## What the player portal exposes when enabled

- a mode selector:
  - auto
  - table talk
  - spoken roleplay
  - attempt / action
- an optional **Addressed to** selector
- an optional **Mechanical target** selector

## Runtime contract

The frontend now sends an explicit `expressionClass` when the assisted layer is enabled.
The backend accepts this as a bounded hint and keeps the existing paper-first arbitration pipeline:

expression -> arbitration -> optional roll -> resolution -> world response

## Why this matters

This is especially useful with local models because it reduces ambiguity at the input layer without forcing every table to use a structured form all the time.
