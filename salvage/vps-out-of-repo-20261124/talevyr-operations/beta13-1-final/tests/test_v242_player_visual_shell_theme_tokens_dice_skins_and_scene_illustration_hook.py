from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding='utf-8')


def test_player_shell_exposes_theme_selector_without_cockpit_growth() -> None:
    html = read('branch_demo_static/table.html')
    table_js = read('branch_demo_static/play-assets/table.js')
    css = read('branch_demo_static/play-assets/play.css')
    assert 'table-theme-select' in html
    assert 'Obsidian' in html
    assert 'Parchemin occulte' in html
    assert 'Lucarne orbitale' in html
    assert 'applyTableTheme' in table_js
    assert 'requestedTableTheme' in table_js
    assert "data-table-theme" in css
    assert '[data-table-theme="obsidian"]' in css
    assert '[data-table-theme="parchment"]' in css
    assert '[data-table-theme="orbital"]' in css
    assert 'table-scene-illustration-draft' in html
    assert 'visual-theme-select' in css


def test_dice_skins_are_theme_driven_but_keep_free_vs_consequence_truth() -> None:
    table_js = read('branch_demo_static/play-assets/table.js')
    css = read('branch_demo_static/play-assets/play.css')
    assert 'currentDiceSkinClass' in table_js
    assert 'die-skin-bone' in table_js
    assert 'die-skin-orbital' in table_js
    assert 'die-skin-obsidian' in table_js
    assert 'die-consequence' in table_js
    assert 'die-free' in table_js
    assert '--table-die-free-bg' in css
    assert '--table-die-consequence-bg' in css
    assert '.die-skin-bone' in css
    assert '.die-skin-orbital' in css


def test_optional_scene_illustration_hook_is_prompt_only_and_non_blocking() -> None:
    engine = read('branch_demo/engine.py')
    html = read('branch_demo_static/table.html')
    table_js = read('branch_demo_static/play-assets/table.js')
    css = read('branch_demo_static/play-assets/play.css')
    assert 'def _scene_illustration_draft_hook' in engine
    assert "'sceneIllustrationDraftHook': _scene_illustration_draft_hook" in engine
    assert "'mode': 'optional_prompt_only'" in engine
    assert "'providerRequired': False" in engine
    assert 'never block play' in engine
    assert 'table-scene-illustration-draft' in html
    assert 'renderSceneIllustrationDraftHook' in table_js
    assert 'sceneIllustrationPromptForClipboard' in table_js
    assert 'tabletop-illustration-placeholder' in css
