from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_main_serves_play_shell_from_branch_static_directory():
    main_text = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert 'BRANCH_STATIC_DIR' in main_text
    assert 'branch_demo_static' in main_text
    assert 'play-assets' in main_text


def test_linux_launcher_defaults_to_jdr_surface_and_preserves_editor_mode():
    text = (ROOT / 'qa' / 'linux' / 'Launch-LangSuite.sh').read_text(encoding='utf-8')
    assert 'SURFACE_MODE="jdr"' in text
    assert '--surface-mode' in text
    assert 'http://127.0.0.1:$BACKEND_PORT/play' in text
    assert 'npm run dev' in text or 'npm run preview' in text


def test_launchers_write_runtime_state_and_stop_scripts_consume_it():
    linux_launch = (ROOT / 'qa' / 'linux' / 'Launch-LangSuite.sh').read_text(encoding='utf-8')
    linux_stop = (ROOT / 'qa' / 'linux' / 'Stop-LangSuite.sh').read_text(encoding='utf-8')
    win_launch = (ROOT / 'qa' / 'windows' / 'Launch-LangSuite.ps1').read_text(encoding='utf-8')
    win_stop = (ROOT / 'qa' / 'windows' / 'Stop-LangSuite.ps1').read_text(encoding='utf-8')
    assert 'launcher-state.json' in linux_launch and 'write_state_file' in linux_launch
    assert 'launcher-state.json' in linux_stop and 'collect_port_owners' in linux_stop
    assert 'launcher-state.json' in win_launch and 'Write-StateFile' in win_launch
    assert 'launcher-state.json' in win_stop and 'Get-NetTCPConnection' in win_stop


def test_hard_reset_scripts_preserve_branch_static_assets():
    linux_reset = (ROOT / 'qa' / 'linux' / 'HardReset-LangSuite.sh').read_text(encoding='utf-8')
    win_reset = (ROOT / 'qa' / 'windows' / 'HardReset-LangSuite.ps1').read_text(encoding='utf-8')
    assert 'branch_demo_static' in linux_reset
    assert 'static/assets' in linux_reset and 'static/index.html' in linux_reset
    assert "static\\assets" in win_reset and "static\\index.html" in win_reset
