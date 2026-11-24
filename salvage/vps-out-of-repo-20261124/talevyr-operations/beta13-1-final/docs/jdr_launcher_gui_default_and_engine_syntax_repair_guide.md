# v265 — Launcher GUI default and engine syntax repair guide

## Purpose

This pass repairs a blocking backend import failure in the JDR archive and restores the expected launcher doctrine:

- the graphical manager is the default `LangSuiteLauncher.sh` entrypoint;
- direct terminal JDR launch remains available explicitly;
- root `Install-LangSuite.sh`, `Launch-LangSuite.sh`, and `Stop-LangSuite.sh` remain simple terminal wrappers.

## Fixed backend failure

The v264 archive could fail before launch with:

```text
SyntaxError: f-string: unmatched '('
```

The error was in `branch_demo/engine.py`, inside a compact debug digest line for scene-window summaries. The expression now uses safe quoting and compiles again.

## Launcher behavior

### Graphical manager, default

From the project root:

```bash
./LangSuiteLauncher.sh
```

This opens the Tkinter manager when the active Python supports Tkinter.

### Direct terminal JDR launch

Use this when you want to bypass the manager:

```bash
./LangSuiteLauncher.sh --jdr
```

Equivalent explicit aliases:

```bash
./LangSuiteLauncher.sh --terminal
./LangSuiteLauncher.sh --launch
```

### Root terminal wrappers

These remain terminal-oriented and do not require Tkinter:

```bash
bash Install-LangSuite.sh
bash Launch-LangSuite.sh
bash Stop-LangSuite.sh
```

## If Tkinter is missing

`python3 LangSuiteLauncher.py` may still report that `_tkinter` is unavailable if the selected Python build lacks Tk support. In that case use the terminal wrappers above, or install/use a Python build with Tkinter support.

On Debian/Ubuntu with the system Python this is usually:

```bash
sudo apt install python3-tk
```

If Homebrew Python is selected first and lacks Tkinter, prefer system Python 3.11/3.12 for the manager, or launch through the terminal wrappers.

## Validation

- `py_compile` covers `main.py`, `branch_demo/router.py`, `branch_demo/engine.py`, `qa/launcher_core.py`, and `LangSuiteLauncher.py`.
- `node --check` covers `play.js`, `table.js`, and `memory-studio.js`.
- Targeted pytest suite v245-v265 passes.
