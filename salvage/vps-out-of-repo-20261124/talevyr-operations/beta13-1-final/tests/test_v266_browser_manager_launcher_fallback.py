from __future__ import annotations

import json
import py_compile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_v266_browser_launcher_module_is_stdlib_and_compiles():
    module = ROOT / 'qa' / 'browser_launcher.py'
    py_compile.compile(str(module), doraise=True)
    text = module.read_text(encoding='utf-8')
    assert 'ThreadingHTTPServer' in text
    assert 'import tkinter' not in text.lower()
    assert 'from tkinter' not in text.lower()
    assert 'npm' in text
    assert 'JDR backend-only' in text
    assert 'Install-LangSuite.sh' in text
    assert 'Launch-LangSuite.sh' in text
    assert 'Stop-LangSuite.sh' in text


def test_v266_launcher_default_has_browser_manager_fallback_and_explicit_terminal_path():
    shell = (ROOT / 'LangSuiteLauncher.sh').read_text(encoding='utf-8')
    assert 'browser-based local manager fallback' in shell
    assert '--browser-manager' in shell
    assert 'qa/browser_launcher.py' in shell
    assert 'exec bash "$ROOT_DIR/qa/linux/Launch-LangSuite.sh" --surface-mode jdr "$@"' in shell

    core = (ROOT / 'qa' / 'launcher_core.py').read_text(encoding='utf-8')
    assert 'Opening the browser-based local manager fallback instead.' in core
    assert 'from qa.browser_launcher import launch_browser_manager' in core
    assert 'no Tkinter, no Vite, no npm for JDR mode' in core


def test_v266_browser_manager_status_and_command_contracts_are_safe():
    import sys
    sys.path.insert(0, str(ROOT))
    from qa.browser_launcher import build_action_command, status_payload

    install_cmd = build_action_command('install', {'surfaceMode': 'jdr'})
    launch_cmd = build_action_command('launch', {'surfaceMode': 'jdr', 'noBrowser': True})
    stop_cmd = build_action_command('stop', {})

    assert install_cmd[-3:] == ['Install-LangSuite.sh', '--surface-mode', 'jdr'] or 'Install-LangSuite.sh' in install_cmd[1]
    assert 'Launch-LangSuite.sh' in launch_cmd[1]
    assert '--surface-mode' in launch_cmd
    assert '--no-browser' in launch_cmd
    assert 'Stop-LangSuite.sh' in stop_cmd[1]

    payload = status_payload()
    assert payload['projectRoot'] == str(ROOT)
    assert payload['surfaceModeDefault'] == 'jdr'
    assert payload['tkFallback'] is True
    json.dumps(payload)


def test_v266_linux_readme_documents_browser_manager_fallback():
    readme = (ROOT / 'qa' / 'linux' / 'README.md').read_text(encoding='utf-8')
    assert 'Graphical manager fallback without Tkinter' in readme
    assert './LangSuiteLauncher.sh --browser-manager' in readme
    assert './LangSuiteLauncher.sh --jdr' in readme
