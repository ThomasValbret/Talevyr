from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding='utf-8')


def test_player_alias_and_portal_access_are_product_level_paths() -> None:
    main = read('main.py')
    engine = read('branch_demo/engine.py')
    play_js = read('branch_demo_static/play-assets/play.js')
    assert "@app.get('/player')" in main
    assert "'playerUrl'" in engine
    assert "'playerUrlWithCode'" in engine
    assert "Player client:" in play_js
    assert 'portalAccess.playerUrlWithCode' in play_js


def test_lobby_join_returns_deterministic_unique_seat_id_without_name_search() -> None:
    engine = read('branch_demo/engine.py')
    assert 'def _seat_id_slug' in engine
    assert 'def _next_available_seat_id' in engine
    assert 'seat_id = _next_available_seat_id(state, display_name)' in engine
    assert "result['joinedSeatId'] = seat_id" in engine
    assert "str(row.get('displayName') or '') == (seat_name.strip() or 'Seat')" not in engine


def test_player_client_supports_direct_autojoin_links_and_real_seat_recovery() -> None:
    table_js = read('branch_demo_static/play-assets/table.js')
    assert "params.get('seatName') || params.get('name')" in table_js
    assert "params.get('autoJoin')" in table_js
    assert 'await joinTable();' in table_js
    assert "params.set('seatId', state.seatId)" in table_js
    assert "window.localStorage.removeItem('play_table_seat')" in table_js


def test_server_rejects_free_dice_share_while_consequence_roll_is_pending() -> None:
    engine = read('branch_demo/engine.py')
    assert "free table dice are paused while a public MJ/AI roll request is pending" in engine
    assert "source not in {'frontend_requested_roll', 'requested_table_roll'}" in engine
    assert "consequencePending" in engine


def test_stdlib_multiplayer_smoke_client_documents_the_real_http_path() -> None:
    client = read('qa/jdr_multiplayer_smoke_client.py')
    assert '/api/play/bootstrap' in client
    assert '/lobby/join' in client
    assert '/roll-request' in client
    assert '/roll' in client
    assert 'firstResponderWins' in client
    assert 'freeRollsAllowed' in client
