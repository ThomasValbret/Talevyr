# LangSuite Linux manager and QA scripts

LangSuite now includes a **real local Debian/Linux management layer** for install, launch, stop, reset, uninstall, and shortcut creation.

Truthful scope:
- this is a real Linux/local installer-manager platform for QA and solo development
- it is **not** a distro package, systemd service, AppImage, Flatpak, or a broader deployment story
- it manages the existing project locally through shell scripts plus a Python/Tkinter manager

## What is included

- `Install-LangSuite.sh` - creates `.venv`, installs Python requirements, skips npm/Vite in default JDR mode, installs/builds frontend dependencies only in explicit editor mode, initializes the local DB, and can optionally create Linux shortcuts
- `Launch-LangSuite.sh` - starts the JDR branch play mode by default on the backend `/play` surface, or the classic backend plus frontend editor path when `--surface-mode editor` is used; the editor can still use the frontend preview server when `--preview-build` is used
- `Stop-LangSuite.sh` - stops the obvious local LangSuite backend/frontend processes without deleting artifacts
- `HardReset-LangSuite.sh` - removes generated artifacts and local DB/test state, with optional `node_modules` and npm cache cleanup
- `Uninstall-LangSuite.sh` - runs a stronger cleanup, removes `.venv`, and can remove desktop/applications-menu shortcuts
- `CreateShortcuts-LangSuite.sh` - creates Linux desktop entries for the manager and the direct launcher
- `../LangSuiteLauncher.py` - opens the cross-platform manager UI

These tools do **not** claim to package runtime databases, vector stores, or any broader deployment environment.

## Fast paths

### Linux / Chromebook: unavailable graphical display

Run the manager as your ordinary user, without `sudo`. The Python launcher
falls back to the browser manager when Tkinter is missing **or** when `tk.Tk()`
cannot connect to the display. A `sudo` invocation of the Python manager stops
with instructions to rerun as your ordinary user.

The browser manager is also available explicitly, including in the original lot 2:

```bash
bash ./GraphwriteRPGLauncher.sh --browser-manager
```

Keep this terminal open. Use the `Console:` URL printed by the manager if the
browser does not open automatically. Choose **Installer / préparer** when the
project dependencies are not installed, wait for completion, then **Lancer** and
**Ouvrir /play**. JDR mode uses the backend and does not install the editor frontend.

To install and launch directly from a terminal:

```bash
bash ./Install-GraphwriteRPG.sh
bash ./Launch-GraphwriteRPG.sh --no-kill-stale-ports
```

Open `http://127.0.0.1:8000/play` after a successful launch. If Debian reports
missing `venv` / `ensurepip`, install the `python3-venv` system package, then rerun
the project installer as your ordinary user.

Open the native Tkinter graphical manager from the repository root:

```bash
./LangSuiteLauncher.sh
# explicit aliases: ./LangSuiteLauncher.sh --gui | --manager | --tkinter
# or: python3 ./LangSuiteLauncher.py
```

Direct terminal launch without the manager:

```bash
./LangSuiteLauncher.sh --jdr
```

Install and create both shortcut sets:

```bash
./qa/linux/Install-LangSuite.sh --create-desktop-shortcut --create-applications-shortcut
```

Launch the default JDR backend-only play shell:

```bash
./qa/linux/Launch-LangSuite.sh
```


Editor install mode, when the visual editor frontend is explicitly needed:

```bash
./qa/linux/Install-LangSuite.sh --surface-mode editor
./qa/linux/Launch-LangSuite.sh --surface-mode editor
```

Stop the local app cleanly:

```bash
./qa/linux/Stop-LangSuite.sh
```

Create shortcuts separately:

```bash
./qa/linux/CreateShortcuts-LangSuite.sh --desktop --applications-menu
```

Uninstall and remove shortcuts:

```bash
./qa/linux/Uninstall-LangSuite.sh --remove-shortcuts --clean-npm-cache
```

Emergency npm repair (user scope):

```bash
./qa/linux/EmergencyNpmRepair-LangSuite.sh --wipe-user-npm-state
```

Emergency npm repair with root-level Debian package reinstall:

```bash
sudo ./qa/linux/EmergencyNpmRepair-LangSuite.sh --wipe-user-npm-state --reinstall-system-node-npm
```

## Expected prerequisites

- bash
- Python 3
- npm in PATH only for explicit `--surface-mode editor` installs/launches
- optional `xdg-open` for browser and desktop integration

Use dry-run mode first on a real Linux machine if you want a safer rehearsal before touching local state. Relative `--log-path` values are resolved from the project root, so `--log-path qa/logs/install.txt` works consistently.

The Linux launch dry-run no longer requires a completed install just to preview the launch plan. If `.venv` or other generated artifacts are missing, the script now reports that softly in dry-run mode instead of failing immediately, while still keeping real launches strict.

The launcher defaults to the JDR branch `/play` surface, waits for backend readiness before opening the browser, frees stale backend/editor ports by default, and in classic editor mode still passes `--strictPort` to Vite so the frontend does not silently drift to another port. The installer no longer downloads npm/Vite dependencies in JDR mode; those retries only apply when editor mode is explicitly selected. It starts real local processes instead of pretending to package the app.

## Validation status

This repo currently supports three increasing levels of confidence:

- **Structural validation**: scripts exist, expose the expected flags, and match the documented paths
- **Dry-run validation**: scripts are exercised on Linux with `--dry-run` to confirm prerequisites, path resolution, and command composition
- **Actual execution**: install / launch / stop / hard reset / uninstall / shortcuts are truly run on Linux end-to-end

Only the third category counts as real Linux proof. Anything less is still partial.


- Emergency npm repair is available via `EmergencyNpmRepair-LangSuite` on this platform.


## Graphical manager fallback without Tkinter

The root entrypoint remains the native Tkinter graphical manager first:

```bash
./LangSuiteLauncher.sh
```

If the active Python cannot import `_tkinter`, the launcher opens a browser-based local manager instead of stopping at a traceback or forcing terminal-only use. This fallback is not the default product identity; it is only a rescue path for Python builds without Tkinter. This fallback uses the Python standard library and exposes buttons for JDR install, launch, stop, hard reset, and emergency npm repair.

You can also open it explicitly:

```bash
./LangSuiteLauncher.sh --browser-manager
```

The direct terminal path remains available:

```bash
./LangSuiteLauncher.sh --jdr
```


## v272 native Tkinter manager signal

The native Tkinter manager is the primary graphical launcher again. Use `./LangSuiteLauncher.sh`, `./LangSuiteLauncher.sh --gui`, `./LangSuiteLauncher.sh --manager`, or `./LangSuiteLauncher.sh --tkinter`. The manager preflight reports whether the active Python can import Tkinter.
