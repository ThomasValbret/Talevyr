from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.engine import (
    _build_gm_hidden_prep_runtime,
    _build_gm_system_prompt_kit,
    _build_session_resume_handle_decay,
)
from branch_demo.generation_manifest import RUNTIME_MECHANISMS


def _base_state() -> dict:
    return {
        'turn': 15,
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
        'actors': {'players': [{'name': 'Mira'}], 'aiPlayers': [], 'npcs': []},
        'history': [],
        'messages': [],
    }


def test_prompt_kit_and_manifest_expose_v199_surface_and_qol_rules():
    kit = _build_gm_system_prompt_kit(language='fr')
    assert 'sessionResumeHandleDecayRules' in kit
    assert 'tableWarmReentryRules' in kit
    assert 'playerHandleComfortRules' in kit
    assert any('ambiance' in rule.lower() or 'table' in rule.lower() for rule in kit['tableWarmReentryRules'])
    assert any('joueurs' in rule.lower() or 'handle' in rule.lower() for rule in kit['playerHandleComfortRules'])

    manifest_entry = next((row for row in RUNTIME_MECHANISMS if row.get('key') == 'gm_session_resume_handle_decay_and_table_reentry_qol'), None)
    assert manifest_entry is not None
    assert 'gmPrepRuntime.sessionResumeHandleDecay' in manifest_entry.get('coreFields', [])


def test_hidden_runtime_marks_resume_handle_briefly_then_adds_two_small_table_comfort_cues():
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
    decay = runtime['sessionResumeHandleDecay']
    contract = runtime['mjOutputContract']

    assert decay['sessionResumeHandleDecayState'] == 'brief_resume_handle'
    assert decay['allowOneAmbientReentryCue'] is True
    assert decay['offerExplicitCurrentHandleCue'] is True
    assert contract['sessionResumeHandleDecayState'] == 'brief_resume_handle'
    assert 'allow_one_short_ambient_reentry_cue' in contract['mustPreserve']
    assert 'name_the_current_handle_cleanly_once_for_player_comfort' in contract['mustPreserve']
    assert 'keep_calling_the_current_handle_a_resume_handle' in contract['forbid']


def test_builder_merges_resume_handle_into_ordinary_scene_after_brief_transition():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionResumeHandleDecay': {
            'sessionResumeHandleDecayState': 'brief_resume_handle',
            'currentHandleHint': 'Question the archivist before the guards return',
        }
    }
    surface = _build_session_resume_handle_decay(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_pause_bookmark_handoff={
            'sessionPauseBookmarkHandoffState': 'current_handle_only',
            'currentHandleHint': 'Question the archivist before the guards return',
        },
        session_restart_contract={'sessionRestartState': 'resume_from_stop_point', 'resumeHandleHint': 'Question the archivist before the guards return'},
    )
    assert surface['sessionResumeHandleDecayState'] == 'merge_into_ordinary_scene_handle'
    assert surface['mergeResumeHandleIntoOrdinaryScene'] is True
    assert surface['clearResumeHandleSpecialMarking'] is True


def test_builder_fully_dissipates_resume_handle_after_merge_or_scene_break():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionResumeHandleDecay': {
            'sessionResumeHandleDecayState': 'merge_into_ordinary_scene_handle',
            'currentHandleHint': 'Question the archivist before the guards return',
        }
    }
    surface = _build_session_resume_handle_decay(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_pause_bookmark_handoff={
            'sessionPauseBookmarkHandoffState': 'current_handle_only',
            'currentHandleHint': 'Question the archivist before the guards return',
        },
        session_restart_contract={'sessionRestartState': 'none'},
    )
    assert surface['sessionResumeHandleDecayState'] == 'fully_dissipated'
    assert surface['fullyDissipateResumeHandle'] is True
    assert surface['doNotKeepMarkingResumeHandle'] is True
