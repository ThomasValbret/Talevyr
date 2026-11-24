# JDR native Tkinter launcher restore guide — v272

## Intent

The graphical launcher is again treated as the primary visible manager path:

```bash
./LangSuiteLauncher.sh
```

This opens the native Python/Tkinter manager when the active Python supports `_tkinter`.

## Explicit aliases

The same native manager path can now be requested explicitly:

```bash
./LangSuiteLauncher.sh --gui
./LangSuiteLauncher.sh --manager
./LangSuiteLauncher.sh --tkinter
```

These aliases are intentionally separate from the direct terminal JDR launch:

```bash
./LangSuiteLauncher.sh --jdr
./LangSuiteLauncher.sh --terminal
./LangSuiteLauncher.sh --launch
```

## Fallback policy

The browser manager remains only a resilience fallback for Python builds that cannot import `_tkinter`, or an explicit escape hatch:

```bash
./LangSuiteLauncher.sh --browser-manager
```

The fallback does not redefine the product default. The default path remains the native Tkinter manager.

## Preflight truth

The Tk manager preflight now reports:

```text
Tkinter importable by current Python: True/False
```

This makes the common Debian/Homebrew-Python failure mode visible without presenting a browser fallback as if it were the normal launcher.

## Windows wrapper note

`LangSuiteLauncher.bat` and `qa/windows/manager.bat` still open the native `.pyw` manager first, but now forward arguments to the Python entrypoint. This preserves future explicit manager/terminal/fallback switches instead of silently dropping them.
