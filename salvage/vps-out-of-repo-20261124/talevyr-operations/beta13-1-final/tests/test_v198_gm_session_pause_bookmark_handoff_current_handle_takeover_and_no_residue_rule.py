from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.engine import (
    _build_gm_hidden_prep_runtime,
    _build_gm_system_prompt_kit,
    _build_session_pause_bookmark_handoff,
)
from branch_demo.generation_manifest import RUNTIME_MECHANISMS


def _base_state() -> dict:
    return {
        'turn': 14,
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


def test_prompt_kit_and_manifest_expose_v198_surfaces():
    kit = _build_gm_system_prompt_kit(language='fr')
    assert 'sessionPauseBookmarkHandoffRules' in kit
    assert any('handle courant' in rule.lower() or 'signet' in rule.lower() for rule in kit['sessionPauseBookmarkHandoffRules'])

    manifest_entry = next((row for row in RUNTIME_MECHANISMS if row.get('key') == 'gm_session_pause_bookmark_handoff_current_handle_takeover_and_no_residue_rule'), None)
    assert manifest_entry is not None
    assert 'gmPrepRuntime.sessionPauseBookmarkHandoff' in manifest_entry.get('coreFields', [])


def test_hidden_runtime_names_current_handle_once_after_absorption_then_drops_old_bookmark_wording():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionPauseBookmarkValidity': {
            'sessionPauseBookmarkValidityState': 'absorb_into_ordinary_restart',
        },
        'sessionPauseResumeBookmark': {
            'sessionPauseResumeState': 'resume_from_mid_scene_bookmark',
            'bookmarkHandleHint': 'Question the archivist before the guards return',
        },
        'sessionRestartContract': {
            'sessionRestartState': 'resume_from_stop_point',
            'resumeHandleHint': 'Question the archivist before the guards return',
        },
    }

    runtime = _build_gm_hidden_prep_runtime(state)
    handoff = runtime['sessionPauseBookmarkHandoff']
    contract = runtime['mjOutputContract']

    assert handoff['sessionPauseBookmarkHandoffState'] == 'handoff_to_current_handle'
    assert handoff['currentHandleHint'] == 'Question the archivist before the guards return'
    assert contract['sessionPauseBookmarkHandoffState'] == 'handoff_to_current_handle'
    assert 'after_absorption_name_only_the_current_handle_once' in contract['mustPreserve']
    assert 'mention_the_old_mid_scene_bookmark_again_after_handoff' in contract['forbid']


def test_builder_switches_to_current_handle_only_after_transition_beat():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionPauseBookmarkHandoff': {
            'sessionPauseBookmarkHandoffState': 'handoff_to_current_handle',
            'currentHandleHint': 'Question the archivist before the guards return',
        }
    }
    surface = _build_session_pause_bookmark_handoff(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_pause_resume_bookmark={'sessionPauseResumeState': 'none', 'bookmarkHandleHint': 'Question the archivist before the guards return'},
        session_pause_bookmark_validity={'sessionPauseBookmarkValidityState': 'none'},
        session_restart_contract={'sessionRestartState': 'resume_from_stop_point', 'resumeHandleHint': 'Question the archivist before the guards return'},
    )
    assert surface['sessionPauseBookmarkHandoffState'] == 'current_handle_only'
    assert surface['currentHandleOnly'] is True
    assert surface['doNotMentionOldBookmarkAgain'] is True


def test_builder_clears_handoff_on_scene_break():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionPauseBookmarkHandoff': {
            'sessionPauseBookmarkHandoffState': 'current_handle_only',
            'currentHandleHint': 'Question the archivist before the guards return',
        }
    }
    surface = _build_session_pause_bookmark_handoff(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'scene_break'},
        session_pause_resume_bookmark={'sessionPauseResumeState': 'none'},
        session_pause_bookmark_validity={'sessionPauseBookmarkValidityState': 'flatten_to_reset'},
        session_restart_contract={'sessionRestartState': 'none'},
    )
    assert surface['sessionPauseBookmarkHandoffState'] == 'fresh_scene_reset'
    assert surface['clearOldBookmarkMention'] is True
    assert surface['doNotMentionOldBookmarkAgain'] is True
