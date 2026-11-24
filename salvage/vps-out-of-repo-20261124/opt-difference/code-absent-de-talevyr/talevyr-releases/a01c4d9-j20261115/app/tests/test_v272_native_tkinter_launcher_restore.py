from __future__ import annotations

import py_compile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_v272_root_launcher_defaults_to_native_tkinter_manager_with_explicit_aliases():
    shell = (ROOT / 'LangSuiteLauncher.sh').read_text(encoding='utf-8')
    assert 'Default = graphical manager (native Tkinter)' in shell
    assert '--gui' in shell
    assert '--manager' in shell
    assert '--tkinter' in shell
    assert 'exec python3 "$ROOT_DIR/LangSuiteLauncher.py" "$@"' in shell
    assert 'exec bash "$ROOT_DIR/qa/linux/Launch-LangSuite.sh" --surface-mode jdr "$@"' in shell
    assert '--browser-manager' in shell


def test_v272_launcher_core_exposes_tkinter_preflight_truth_without_display_requirement():
    core_path = ROOT / 'qa' / 'launcher_core.py'
    py_compile.compile(str(core_path), doraise=True)
    text = core_path.read_text(encoding='utf-8')
    assert 'def tkinter_available()' in text
    assert 'Tkinter importable by current Python' in text
    assert 'Tkinter Manager' in text
    assert 'fallback browser manager handles missing Tkinter or an unavailable display' in text


def test_v272_windows_batch_launchers_keep_native_manager_and_forward_args():
    root_bat = (ROOT / 'LangSuiteLauncher.bat').read_text(encoding='utf-8')
    manager_bat = (ROOT / 'qa' / 'windows' / 'manager.bat').read_text(encoding='utf-8')
    assert 'LangSuiteLauncher.pyw" %*' in root_bat
    assert 'LangSuiteLauncher.py" %*' in root_bat
    assert 'LangSuiteLauncher.pyw" %*' in manager_bat
