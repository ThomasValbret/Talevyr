from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.engine import (
    _build_gm_hidden_prep_runtime,
    _build_gm_system_prompt_kit,
    _build_session_pause_bookmark_validity,
)
from branch_demo.generation_manifest import RUNTIME_MECHANISMS


def _base_state() -> dict:
    return {
        'turn': 13,
        'scene': {
            'status': 'active',
            'objective': 'Question the archivist before the guards return',
            'danger': 'Night curfew approaching',
        },
        'meta': {'currentSaveSlot': 'camp_alpha_autosave'},
        'gmRegieMemory': {},
        'gmPrepRuntime': {},
        'worldMemory': {'currentSceneNo': 4},
        'preparedScenario': {'fronts': [], 'activeFront': {}, 'openThreads': []},
        'actors': {'players': [], 'aiPlayers': [], 'npcs': []},
        'history': [],
        'messages': [],
    }


def test_prompt_kit_and_manifest_expose_v197_surfaces():
    kit = _build_gm_system_prompt_kit(language='fr')
    assert 'sessionPauseBookmarkValidityRules' in kit
    assert any('signe' in rule.lower() or 'signet' in rule.lower() for rule in kit['sessionPauseBookmarkValidityRules'])

    manifest_entry = next((row for row in RUNTIME_MECHANISMS if row.get('key') == 'gm_session_pause_bookmark_validity_absorption_and_flattening_rule'), None)
    assert manifest_entry is not None
    assert 'gmPrepRuntime.sessionPauseBookmarkValidity' in manifest_entry.get('coreFields', [])


def test_hidden_runtime_keeps_old_bookmark_special_only_for_the_immediate_resume():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionStopAuthority': {
            'sessionStopAuthorityState': 'table_stop',
            'stopPointKind': 'paused_in_state',
            'saveSnapshotSlotName': 'camp_alpha_autosave',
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
    validity = runtime['sessionPauseBookmarkValidity']
    contract = runtime['mjOutputContract']

    assert validity['sessionPauseBookmarkValidityState'] == 'valid_mid_scene_resume'
    assert validity['bookmarkStillValidAsResume'] is True
    assert contract['sessionPauseBookmarkValidityState'] == 'valid_mid_scene_resume'
    assert 'use_the_old_mid_scene_bookmark_only_as_a_brief_resume_anchor' in contract['mustPreserve']
    assert 'keep_an_old_mid_scene_bookmark_special_for_too_long' in contract['forbid']


def test_builder_absorbs_bookmark_into_ordinary_restart_after_it_has_already_served():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionPauseBookmarkValidity': {
            'sessionPauseBookmarkValidityState': 'valid_mid_scene_resume',
        },
        'sessionPauseResumeBookmark': {
            'sessionPauseResumeState': 'resume_from_mid_scene_bookmark',
            'bookmarkHandleHint': 'Question the archivist before the guards return',
        },
    }

    surface = _build_session_pause_bookmark_validity(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_closure_discipline={'sessionClosureState': 'continue_play'},
        session_pause_resume_bookmark={'sessionPauseResumeState': 'none'},
        session_restart_contract={'sessionRestartState': 'resume_from_stop_point'},
        session_carryover_gate={'sessionCarryoverState': 'no_carryover'},
    )
    assert surface['sessionPauseBookmarkValidityState'] == 'absorb_into_ordinary_restart'
    assert surface['absorbBookmarkIntoOrdinaryRestart'] is True
    assert surface['clearBookmarkSpecialHandling'] is True


def test_builder_flattens_old_bookmark_when_session_logic_has_taken_over():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionPauseBookmarkValidity': {
            'sessionPauseBookmarkValidityState': 'valid_mid_scene_resume',
        },
        'sessionPauseResumeBookmark': {
            'sessionPauseResumeState': 'resume_from_mid_scene_bookmark',
            'bookmarkHandleHint': 'Question the archivist before the guards return',
        },
    }

    surface = _build_session_pause_bookmark_validity(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_closure_discipline={'sessionClosureState': 'session_soft_close'},
        session_pause_resume_bookmark={'sessionPauseResumeState': 'none'},
        session_restart_contract={'sessionRestartState': 'none'},
        session_carryover_gate={'sessionCarryoverState': 'no_carryover'},
    )
    assert surface['sessionPauseBookmarkValidityState'] == 'flatten_to_reset'
    assert surface['flattenOldBookmark'] is True
    assert surface['clearBookmarkSpecialHandling'] is True
