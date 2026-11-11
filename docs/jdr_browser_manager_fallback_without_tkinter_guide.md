# v266 — Browser manager fallback without Tkinter

## Problem

The expected default entrypoint is still a graphical console:

```bash
./LangSuiteLauncher.sh
```

On some Debian setups, especially when `python3` points to a Homebrew Python, the interpreter does not ship `_tkinter`. In that situation, the previous build could only print terminal commands. That preserved operability, but it violated the product expectation that the graphical console is the default path.

## Change

v266 keeps the Tk manager as the preferred native GUI, but adds a browser-based local manager fallback.

If Tkinter is unavailable:

```text
./LangSuiteLauncher.sh
  → LangSuiteLauncher.py
  → qa.launcher_core.launch_gui()
  → Tk import fails
  → qa.browser_launcher.launch_browser_manager()
  → browser console opens locally
```

The fallback uses only Python standard library modules:

- `http.server`
- `subprocess`
- `threading`
- `urllib`
- `webbrowser`

It does not require:

- Tkinter;
- Vite;
- npm;
- frontend dev server;
- FastAPI already running.

## UI actions

The fallback exposes buttons for:

- JDR install / setup;
- JDR launch;
- stop;
- hard reset;
- emergency npm repair;
- opening `/play`;
- opening `/table`.

The JDR path remains backend-only. The editor path remains explicit.

## Explicit entrypoints

Default graphical console, with native Tk if available, browser fallback otherwise:

```bash
./LangSuiteLauncher.sh
```

Explicit browser manager:

```bash
./LangSuiteLauncher.sh --browser-manager
```

Explicit terminal JDR launch:

```bash
./LangSuiteLauncher.sh --jdr
```

## Doctrine

The graphical console is the base path. Terminal scripts are still first-class rescue tools, but the absence of `_tkinter` should no longer erase the graphical control surface.
