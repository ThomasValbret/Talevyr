# v265 — Launcher GUI default and engine syntax repair

## Trigger

The v264 archive failed during backend import from the root launcher:

```text
SyntaxError: f-string: unmatched '('
```

The user also noted that the graphical console had disappeared from the default path, while it should remain the base entrypoint.

## Changes

### 1. Backend import repair

Fixed the malformed f-string in `branch_demo/engine.py` so `main.py` imports again and the backend can start.

### 2. Graphical launcher restored as default

`LangSuiteLauncher.sh` now opens the graphical manager by default again:

```bash
./LangSuiteLauncher.sh
```

Direct terminal JDR launch remains available through explicit flags:

```bash
./LangSuiteLauncher.sh --jdr
./LangSuiteLauncher.sh --terminal
./LangSuiteLauncher.sh --launch
```

### 3. Root wrappers preserved

The root wrappers remain available for direct terminal use:

```bash
bash Install-LangSuite.sh
bash Launch-LangSuite.sh
bash Stop-LangSuite.sh
```

### 4. Documentation and tests

Updated Linux README and repository readme language. Added a v265 regression test for:

- engine syntax/import repair;
- graphical manager as default `LangSuiteLauncher.sh` behavior;
- explicit direct terminal JDR launch escape hatch.

## Validation

```text
bash -n OK
py_compile OK
node --check OK
pytest v264+v265: 7 passed
pytest v245-v265 targeted: 53 passed
```

## Remaining note

If the selected Python lacks `_tkinter`, the graphical manager cannot open under that interpreter. The terminal wrappers still work, and the manager can be used with a Python build that includes Tkinter.
