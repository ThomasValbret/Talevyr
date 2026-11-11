# v232 — post-commit re-read guidance, bounded runtime truth focus, and no-auto-verification discipline pass report

## Summary

This pass adds a bounded post-commit reread layer to the MJ cockpit.

After an explicit cockpit commit, the operator can now see what to reread first in the current runtime truth, without any fake verification or success claim.

## What changed

- Added `branch_demo/cockpit_post_commit_reread_truth.py`
- Wired `postCommitRereadDiscipline` and `postCommitRereadRows` into `operatorCockpit`
- Added dedicated cockpit containers in `/play`
- Updated the play-shell JS to render the new reread guidance
- Added a targeted test for helper truth, `/play` exposure, and no table leak

## Validation

- Python compile: passed
- JS syntax check: passed
- Targeted v232 pytest block: passed

## Honest note

This pass does not verify runtime success.
It only guides the operator toward the existing runtime truth that should be reread first.
