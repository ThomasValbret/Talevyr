from __future__ import annotations

import py_compile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_v265_engine_import_syntax_repaired():
    py_compile.compile(str(ROOT / 'branch_demo' / 'engine.py'), doraise=True)
    py_compile.compile(str(ROOT / 'main.py'), doraise=True)


def test_v265_langsuite_launcher_sh_defaults_to_graphical_manager():
    text = (ROOT / 'LangSuiteLauncher.sh').read_text(encoding='utf-8')
    assert 'Default = graphical manager' in text
    assert 'exec python3 "$ROOT_DIR/LangSuiteLauncher.py" "$@"' in text
    assert 'exec bash "$ROOT_DIR/qa/linux/Launch-LangSuite.sh" --surface-mode jdr "$@"' in text
    assert '"${1:-}" == "--jdr"' in text
    assert '"${1:-}" == "--terminal"' in text
    assert '"${1:-}" == "--launch"' in text


def test_v265_readme_documents_gui_default_and_terminal_escape_hatch():
    readme = (ROOT / 'qa' / 'linux' / 'README.md').read_text(encoding='utf-8')
    assert './LangSuiteLauncher.sh' in readme
    assert './LangSuiteLauncher.sh --jdr' in readme
