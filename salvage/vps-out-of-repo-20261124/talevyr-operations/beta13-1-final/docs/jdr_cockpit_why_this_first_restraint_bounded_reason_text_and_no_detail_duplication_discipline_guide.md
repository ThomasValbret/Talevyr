# JDR cockpit why-this-first restraint, bounded reason text, and no-detail-duplication discipline guide

## Goal

After v234, the cockpit could already say which detailed section should be opened first.

The remaining weakness was **reason duplication**:

- the single-glance seam flow already hinted at the next operator move,
- the detail-opening block already pointed to a first section,
- and some of the wording risked repeating the same content in slightly different forms.

This pass keeps the cockpit bounded.
It does not add a new verbose operator workflow.

## What changed

### 1. A bounded `whyThisFirst` layer now exists behind the follow-up guidance

The cockpit now computes a compact `whyThisFirstRows` layer.

This layer does **not** restate the whole detailed block.
It only adds a short reason for why that block is the best first follow-up right now.

### 2. Reason text is deliberately short and restrained

The new layer uses bounded reason text only.

Examples of supported reason shapes are:

- a recent explicit commit exists, so reread runtime truth first,
- the seam is still staged only, so preview is the quickest bounded detail,
- the operator snapshot is the quickest truthful re-entry point.

The goal is to tell the operator **why this first**, not to pre-copy the content of the section they are about to open.

### 3. The follow-up rendering no longer duplicates the reason in full sentence form

The follow-up block now prefers a compact structure:

- `Open X first.`
- `Why first: ...`
- bounded cockpit reminder.

This avoids duplicating the same rationale inside both the lead sentence and the reason sentence.

### 4. The truth remains cockpit-only

The new `whyThisFirstRows` layer is exposed only inside `operatorCockpit` / cockpit-facing surfaces.

It is not added to ordinary table-facing output.

## Truth boundary

This pass does **not**:

- create a new cockpit wizard,
- force a workflow,
- simulate runtime success,
- or leak cockpit reasoning into the table surface.

It only adds a restrained explanation for the already-selected first follow-up block.
