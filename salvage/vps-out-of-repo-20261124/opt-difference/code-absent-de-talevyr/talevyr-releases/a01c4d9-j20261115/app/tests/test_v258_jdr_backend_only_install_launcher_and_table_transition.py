from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_linux_jdr_install_skips_npm_and_preserves_editor_mode():
    text = (ROOT / 'qa' / 'linux' / 'Install-LangSuite.sh').read_text(encoding='utf-8')
    assert 'SURFACE_MODE="jdr"' in text
    assert '--surface-mode' in text
    assert 'JDR install mode: skipping frontend npm dependencies' in text
    assert 'Installing frontend dependencies for editor mode' in text
    assert 'require_command npm' in text
    assert '[[ "$SURFACE_MODE" == "editor" ]]' in text


def test_linux_launcher_cleans_stale_ports_and_reports_backend_log_tail():
    text = (ROOT / 'qa' / 'linux' / 'Launch-LangSuite.sh').read_text(encoding='utf-8')
    assert 'KILL_STALE_PORTS=1' in text
    assert '--no-kill-stale-ports' in text
    assert 'kill_port_owners "$BACKEND_PORT"' in text
    assert 'tail_log_for_error "$logfile"' in text
    assert 'stopping PID $started_pid to avoid a zombie process' in text


def test_manager_install_flags_carry_surface_mode():
    import sys
    qa = ROOT / 'qa'
    sys.path.insert(0, str(qa))
    import launcher_core  # noqa: WPS433
    linux_flags = launcher_core.build_install_flags(dry_run=True, platform_name='linux')
    win_flags = launcher_core.build_install_flags(dry_run=True, platform_name='windows')
    assert linux_flags[:2] == ['--surface-mode', 'jdr']
    assert win_flags[:2] == ['-SurfaceMode', 'jdr']


def test_handoff_targets_real_table_not_player_alias():
    main = (ROOT / 'main.py').read_text(encoding='utf-8')
    play_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.js').read_text(encoding='utf-8')
    table_js = (ROOT / 'branch_demo_static' / 'play-assets' / 'table.js').read_text(encoding='utf-8')
    table_html = (ROOT / 'branch_demo_static' / 'table.html').read_text(encoding='utf-8')
    css = (ROOT / 'branch_demo_static' / 'play-assets' / 'play.css').read_text(encoding='utf-8')
    assert 'target = f"/table?session={session_id}"' in main
    assert 'portal.tableUrlWithCode' in play_js
    assert 'return `/table?session=${sid}' in play_js
    assert "return currentPhase() === 'in_play';" in table_js
    assert '<h1>Table joueur</h1>' in table_html
    assert 'v258 — live player table must become the main surface after handoff' in css
