from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PLAY_HTML = ROOT / 'branch_demo_static' / 'play.html'
PLAY_JS = ROOT / 'branch_demo_static' / 'play-assets' / 'play.js'
ENGINE = ROOT / 'branch_demo' / 'engine.py'
CSS = ROOT / 'branch_demo_static' / 'play-assets' / 'play.css'


def read(path: Path) -> str:
    return path.read_text(encoding='utf-8')


def test_launch_room_exposes_host_corridor_controls_votes_and_phase_status():
    html = read(PLAY_HTML)
    js = read(PLAY_JS)
    css = read(CSS)
    assert 'launch-room-corridor' in html
    assert 'launch-room-phase-status' in html
    assert 'launch-room-vote-status' in html
    assert 'launch-room-manager-code' in html
    assert 'launch-room-phase-build' in html
    assert 'launch-room-phase-play' in html
    assert 'function renderLaunchRoomPhaseStatus' in js
    assert 'function renderLaunchRoomVoteStatus' in js
    assert 'function advanceLaunchRoomPhase' in js
    assert "advanceLaunchRoomPhase('character_build')" in js
    assert "advanceLaunchRoomPhase('in_play')" in js
    assert '.launch-room-corridor' in css
    assert '.active-phase-button' in css


def test_staged_launch_checkbox_is_no_longer_ignored_by_bootstrap_payload():
    js = read(PLAY_JS)
    assert "stagedLaunch: form.get('stagedLaunch') === 'on'" in js
    assert 'stagedLaunch: true,\n      managerCode' not in js
    assert "if (String((session.lobby || session.state?.lobby || {}).phase || '') !== 'in_play') renderLaunchRoom(session);" in js


def test_backend_lobby_summary_carries_compact_launch_corridor_truth():
    engine = read(ENGINE)
    assert 'def _launch_corridor_summary' in engine
    assert "'version': 'launch_corridor_v1'" in engine
    assert "'activeVoteCategories'" in engine
    assert "'validatedAiSlots'" in engine
    assert "'fallbackRoleCount'" in engine
    assert "'embeddingDeclared'" in engine
    assert "'launchCorridor': _launch_corridor_summary" in engine
