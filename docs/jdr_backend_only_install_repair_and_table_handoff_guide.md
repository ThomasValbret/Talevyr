# JDR v258 — Backend-only install repair and table handoff guide

## Default JDR path

The default JDR path is backend-only:

```bash
bash qa/linux/Install-LangSuite.sh --surface-mode jdr
bash qa/linux/Launch-LangSuite.sh --surface-mode jdr
```

It serves `/play`, `/player`, and `/table` from the backend static shell. It does not require npm, Vite, or frontend dependency download.

## Editor path

Use editor mode only when the visual editor frontend is explicitly needed:

```bash
bash qa/linux/Install-LangSuite.sh --surface-mode editor
bash qa/linux/Launch-LangSuite.sh --surface-mode editor
```

This is the only path that should install npm dependencies or launch Vite.

## Launch behavior

The Linux launcher now frees stale ports by default. Disable this only when intentionally keeping another service on the port:

```bash
bash qa/linux/Launch-LangSuite.sh --no-kill-stale-ports
```

If backend readiness fails, the launcher stops the PID it started and prints the last backend log lines.

## Table handoff

After the host advances the lobby to `in_play`, `/play?session=...` redirects to `/table?session=...`. The table can render live read-only state even before the viewer claims a player seat. Declarations remain disabled until a seat and actor are linked.
