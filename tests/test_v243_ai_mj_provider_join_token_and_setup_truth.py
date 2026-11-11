from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding='utf-8')


def test_live_handoff_preserves_player_join_code_and_prefers_player_surface() -> None:
    main = read('main.py')
    play_js = read('branch_demo_static/play-assets/play.js')
    engine = read('branch_demo/engine.py')
    assert "target = f\"/player?session={session_id}\"" in main
    assert "target += f\"&joinCode={join_code}\"" in main
    assert 'portal.playerUrlWithCode' in play_js
    assert 'return `/player?session=${sid}${code ? `&joinCode=${encodeURIComponent(code)}` : \'\'}`;' in play_js
    assert "'playerUrlWithCode'" in engine


def test_setup_surface_explains_ai_mj_players_and_staged_launch_impact() -> None:
    html = read('branch_demo_static/play.html')
    play_js = read('branch_demo_static/play-assets/play.js')
    css = read('branch_demo_static/play-assets/play.css')
    assert 'setup-truth-summary' in html
    assert 'provider-truth-summary' in html
    assert 'AI-controlled party members or companions. This is not the MJ.' in html
    assert 'Default: the AI is the MJ' in html
    assert 'Checked: players join and prepare first. Unchecked: live scene opens immediately' in html
    assert 'function renderSetupTruth' in play_js
    assert 'MJ IA par défaut' in play_js
    assert '.setup-truth-summary' in css


def test_jdr_provider_catalog_only_lists_wired_play_providers_and_openai_is_supported() -> None:
    content = read('branch_demo/content.py')
    providers = read('branch_demo/providers.py')
    play_js = read('branch_demo_static/play-assets/play.js')
    assert 'playBranchSupported' in content
    assert 'return ordered' in content
    assert "if normalized == 'openai':" in providers
    assert "Missing API key environment variable" in providers
    assert "https://api.openai.com/v1" in providers
    assert 'Only providers wired to the JDR AI MJ path are listed here.' in read('branch_demo_static/play.html')
    assert 'function renderProviderTruth' in play_js
    assert 'provider-backed AI MJ' in play_js
