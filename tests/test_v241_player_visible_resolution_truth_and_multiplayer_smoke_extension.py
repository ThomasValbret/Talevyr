from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding='utf-8')


def test_backend_exposes_player_facing_table_resolution_truth_without_cockpit_extension() -> None:
    engine = read('branch_demo/engine.py')
    assert 'def _table_resolution_truth' in engine
    assert "'tableResolutionTruth': _table_resolution_truth(state, actor_id=actor_id, seat_id=seat_id)" in engine
    assert "'tableResolutionTruth': _table_resolution_truth(state)" in engine
    assert "not a cockpit surface" in engine
    assert "consequenceBearing" in engine
    assert "free_roll_candidate" in engine


def test_roll_resolution_now_touches_table_sync_for_real_multiplayer_visibility() -> None:
    engine = read('branch_demo/engine.py')
    assert "_touch_table_sync(state, kind='roll_resolution' if str(request_id or '') else 'manual_table_roll')" in engine
    assert "_touch_table_sync(state, kind='free_roll_candidate')" in engine


def test_player_table_renders_resolution_truth_card() -> None:
    html = read('branch_demo_static/table.html')
    table_js = read('branch_demo_static/play-assets/table.js')
    css = read('branch_demo_static/play-assets/play.css')
    assert 'table-resolution-truth' in html
    assert 'Dernière résolution visible' in html
    assert 'renderTableResolutionTruth' in table_js
    assert 'tableResolutionTruth' in table_js
    assert 'tabletop-resolution-consequence' in css
    assert 'tabletop-resolution-free' in css


def test_multiplayer_smoke_client_checks_resolution_truth_history_tray_and_sync_mutation() -> None:
    client = read('qa/jdr_multiplayer_smoke_client.py')
    assert 'tableResolutionTruth' in client
    assert "'roll_resolution'" in client
    assert "dice tray last roll is not linked" in client
    assert 'visible history does not carry the resolved requested roll' in client
    assert 'consequence-bearing resolution truth' in client
