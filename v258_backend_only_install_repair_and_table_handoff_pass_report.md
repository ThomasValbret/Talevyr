# v258 — Backend-only install repair and real player table handoff

## Summary

This pass fixes the user-observed launch/install regressions and makes the post-preparation handoff target the real player table.

## Implemented

- JDR install mode is backend-only by default.
- Linux and Windows installers skip npm/Vite unless `editor` mode is explicit.
- Manager install actions now pass the selected surface mode.
- Linux launcher frees stale backend/editor ports by default and exposes `--no-kill-stale-ports`.
- Linux launcher tails backend logs and kills the started PID if readiness fails.
- Backend readiness timeout default increased to 90 seconds.
- Linux installer prefers Python 3.12/3.11 when available and warns on 3.13/3.14.
- `/play?session=...` now redirects to `/table?session=...` once in play.
- Launch-room handoff now targets `/table`, not the `/player` alias.
- `/table` renders live content as spectator/read-only even without an already claimed seat.
- Live table layout gives the play section the dominant space.

## Validation

```text
bash -n qa/linux/Install-LangSuite.sh OK
bash -n qa/linux/Launch-LangSuite.sh OK
Install-LangSuite.sh --dry-run --surface-mode jdr: skips npm/Vite OK
Install-LangSuite.sh --dry-run --surface-mode editor: keeps npm/Vite path OK
py_compile targeted OK
node --check play.js OK
node --check table.js OK
node --check memory-studio.js OK
python tests/linux_qa_sanity.py OK
python tests/windows_qa_sanity.py OK
pytest targeted v245-v258: 32 passed
```

## Limits

No Playwright browser QA was performed. The player table is improved but not fully redesigned.
