from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.engine import (
    _build_gm_hidden_prep_runtime,
    _build_gm_system_prompt_kit,
    _build_session_pause_resume_bookmark,
)
from branch_demo.generation_manifest import RUNTIME_MECHANISMS


def _base_state() -> dict:
    return {
        'turn': 12,
        'scene': {'status': 'active', 'objective': 'Question the archivist before the guards return', 'danger': 'Night curfew approaching'},
        'meta': {'currentSaveSlot': 'camp_alpha_autosave'},
        'gmRegieMemory': {},
        'gmPrepRuntime': {},
        'worldMemory': {'currentSceneNo': 4},
        'preparedScenario': {'fronts': [], 'activeFront': {}, 'openThreads': []},
        'actors': {'players': [], 'aiPlayers': [], 'npcs': []},
        'history': [],
        'messages': [],
    }


def test_prompt_kit_and_manifest_expose_v196_surfaces():
    kit = _build_gm_system_prompt_kit(language='fr')
    assert 'sessionPauseResumeRules' in kit
    assert any('signet' in rule.lower() or 'pause' in rule.lower() for rule in kit['sessionPauseResumeRules'])

    state = _base_state()
    state['meta']['tableStopSignal'] = {'requested': True, 'reason': 'fatigue', 'saveRequested': True}
    runtime = _build_gm_hidden_prep_runtime(state)
    assert runtime['sessionPauseResumeBookmark']['sessionPauseResumeState'] == 'bookmark_saved'

    manifest_entry = next((row for row in RUNTIME_MECHANISMS if row.get('key') == 'gm_session_pause_resume_mid_scene_bookmark_and_no_retro_closure'), None)
    assert manifest_entry is not None
    assert 'gmPrepRuntime.sessionPauseResumeBookmark' in manifest_entry.get('coreFields', [])


def test_table_pause_saves_one_minimal_mid_scene_bookmark_without_closing_scene():
    state = _base_state()
    state['meta']['tableStopSignal'] = {'requested': True, 'reason': 'timebox', 'saveRequested': True, 'note': 'pause before archivist answer'}

    runtime = _build_gm_hidden_prep_runtime(state)
    bookmark = runtime['sessionPauseResumeBookmark']
    contract = runtime['mjOutputContract']

    assert bookmark['sessionPauseResumeState'] == 'bookmark_saved'
    assert bookmark['bookmarkKind'] == 'mid_scene_pause'
    assert bookmark['bookmarkHandleHint'] == 'Question the archivist before the guards return'
    assert bookmark['bookmarkMustStayMinimal'] is True

    assert 'save_one_minimal_mid_scene_bookmark_without_closing_the_scene' in contract['mustPreserve']
    assert 'pretend_the_table_pause_was_a_fictional_scene_end' in contract['forbid']


def test_resume_after_table_pause_uses_mid_scene_bookmark_without_replay_or_retro_close():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionStopAuthority': {
            'sessionStopAuthorityState': 'table_stop',
            'stopPointKind': 'paused_in_state',
            'saveSnapshotSlotName': 'camp_alpha_autosave',
            'saveSnapshotNoteHint': 'pause before archivist answer',
        },
        'sessionPauseResumeBookmark': {
            'sessionPauseResumeState': 'bookmark_saved',
            'bookmarkKind': 'mid_scene_pause',
            'bookmarkHandleHint': 'Question the archivist before the guards return',
            'bookmarkSource': 'scene_objective',
            'bookmarkSaveSlotName': 'camp_alpha_autosave',
        },
    }

    runtime = _build_gm_hidden_prep_runtime(state)
    bookmark = runtime['sessionPauseResumeBookmark']
    policy = runtime['interventionPolicy']
    contract = runtime['mjOutputContract']

    assert bookmark['sessionPauseResumeState'] == 'resume_from_mid_scene_bookmark'
    assert bookmark['resumeFromMidSceneBookmark'] is True
    assert bookmark['bookmarkHandleHint'] == 'Question the archivist before the guards return'

    assert policy['sessionPauseResumeState'] == 'resume_from_mid_scene_bookmark'
    assert contract['sessionPauseResumeState'] == 'resume_from_mid_scene_bookmark'
    assert 'resume_the_open_scene_from_the_saved_mid_scene_bookmark' in contract['mustPreserve']
    assert 'return_quickly_to_the_next_playable_decision_after_the_bookmark' in contract['mustPreserve']
    assert 'replay_the_paused_scene_from_the_beginning' in contract['forbid']
    assert 'retroactively_close_the_open_scene_before_resuming' in contract['forbid']
    assert 'pretend_the_table_pause_was_a_fictional_scene_end' in contract['forbid']


def test_builder_pause_resume_surface_directly():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionStopAuthority': {
            'sessionStopAuthorityState': 'table_stop',
            'stopPointKind': 'paused_in_state',
            'saveSnapshotSlotName': 'camp_alpha_autosave',
        }
    }
    surface = _build_session_pause_resume_bookmark(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_closure_discipline={'sessionClosureState': 'continue_play'},
        session_stop_authority={'sessionStopAuthorityState': 'none'},
        open_scenario_objectives={'objectiveCount': 1, 'dominantObjective': 'Question the archivist before the guards return'},
        short_forecast=[{'title': 'The archivist hesitates.'}],
    )
    assert surface['sessionPauseResumeState'] == 'resume_from_mid_scene_bookmark'
    assert surface['bookmarkKind'] == 'mid_scene_pause'
    assert surface['doNotReplayPausedScene'] is True
