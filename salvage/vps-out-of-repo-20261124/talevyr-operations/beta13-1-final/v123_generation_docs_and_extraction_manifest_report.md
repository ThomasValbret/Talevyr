# v123 — generation docs and extraction manifest report

## Summary

This pass focused on **documentation quality and discoverability** for the JDR branch world/scenario generator.
The goal was not to rename features or add hollow complexity, but to make the existing generation stack explicit, legible, and extractable later.

## What changed

### 1. Detailed natural-language documentation

The following documents were significantly expanded or added:

- `docs/jdr_world_and_scenario_generation_guide.md`
- `docs/jdr_memory_connector_roadbook.md`
- `docs/jdr_generation_mechanism_reference.md`
- `docs/jdr_generator_extraction_roadmap.md`

These now explain the generator in both:

- natural language (what each mechanism means in play)
- technical language (what each mechanism does in code)

### 2. Generation docs manifest

New module:

- `branch_demo/generation_manifest.py`

New endpoint:

- `GET /api/play/generation/docs`

This endpoint exposes:

- mechanism counts by layer
- detailed mechanism inventory
- documentation paths
- memory bridge summary
- extraction seams

### 3. Memory connector manifest enrichment

The memory connector manifest now also points to:

- mechanism reference doc
- extraction roadmap doc

### 4. Human-readable docs page

New page:

- `/generation-guide`

This page is intentionally lightweight. It surfaces the live generation manifest and points readers toward the detailed markdown docs.

## Mechanism inventory snapshot

Current generated docs manifest exposes:

- world mechanisms
- campaign mechanisms
- runtime mechanisms

Total mechanisms currently described: **39**.

## Memory connector state

Connector count remains unchanged in this pass:

- total: **9**
- HTTP: **3**
- Python: **6**

This pass did not change the memory bridge surface; it documented it more explicitly.

## Validation

Validated with:

- Python compilation
- docs manifest endpoint tests
- world/campaign/memory docs tests
- launcher integration test
- backend smoke

Result:

- **24 tests passed**
- **1 non-blocking warning** (`python_multipart`)

## Extraction note

This pass also makes a later extraction of the generator easier by explicitly naming the current seams instead of hiding them behind live session state.
