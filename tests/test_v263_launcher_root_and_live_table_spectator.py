from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_linux_launcher_imports_backend_from_project_root():
    text = (ROOT / 'qa' / 'linux' / 'Launch-LangSuite.sh').read_text(encoding='utf-8')
    assert 'Checking backend import before launch' in text
    assert '(cd "$PROJECT_ROOT" && "$PYTHON_EXE" -c "import main; print(\'backend import ok\')")' in text
    assert 'Backend import failed before launch.' in text


def test_tkinter_missing_gets_headless_help_instead_of_traceback():
    text = (ROOT / 'qa' / 'launcher_core.py').read_text(encoding='utf-8')
    assert 'def launch_headless_help' in text
    assert 'Tkinter is unavailable' in text
    assert "{'tkinter', '_tkinter'}" in text
    assert 'bash qa/linux/Launch-LangSuite.sh --surface-mode jdr' in text


def test_live_table_renders_for_spectator_without_claimed_seat():
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    css = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.css').read_text(encoding='utf-8')
    assert "const isLiveTable = phase === 'in_play';" in table_js
    assert 'const showPlaySection = isLiveTable;' in table_js
    assert "document.body?.classList.toggle('tabletop-spectator', showPlaySection && !joined);" in table_js
    assert 'mode spectateur · rejoins un siège pour déclarer une action' in css
    assert 'grid-template-columns: minmax(0, 2.35fr) minmax(280px, 0.78fr);' in css
    assert 'min-height: calc(100vh - 150px);' in css


def test_play_handoff_copy_targets_table_not_player_alias():
    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    assert 'puis envoie les joueurs vers /table.' in play_js
    assert 'rejoignent par /table avec un jeton de partie.' in play_js
    assert 'const url = access.tableUrlWithCode || access.tableUrl || `/table?session=${encodeURIComponent(session.sessionId || \'\')}`;' in play_js
