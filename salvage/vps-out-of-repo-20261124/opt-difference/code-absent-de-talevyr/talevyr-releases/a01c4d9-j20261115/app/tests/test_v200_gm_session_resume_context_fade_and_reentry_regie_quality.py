from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.engine import (
    _build_gm_hidden_prep_runtime,
    _build_gm_system_prompt_kit,
    _build_session_resume_context_fade,
)
from branch_demo.generation_manifest import RUNTIME_MECHANISMS


def _base_state() -> dict:
    return {
        'turn': 16,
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


def test_prompt_kit_and_manifest_expose_v200_surface_and_two_small_regie_quality_rules():
    kit = _build_gm_system_prompt_kit(language='fr')
    assert 'sessionResumeContextFadeRules' in kit
    assert 'ambientContinuityCueRules' in kit
    assert 'consequenceForwardCueRules' in kit
    assert any('ambiance' in rule.lower() or 'continuité' in rule.lower() for rule in kit['ambientContinuityCueRules'])
    assert any('conséquence' in rule.lower() or 'pression' in rule.lower() for rule in kit['consequenceForwardCueRules'])

    manifest_entry = next((row for row in RUNTIME_MECHANISMS if row.get('key') == 'gm_session_resume_context_fade_and_reentry_regie_quality'), None)
    assert manifest_entry is not None
    assert 'gmPrepRuntime.sessionResumeContextFade' in manifest_entry.get('coreFields', [])


def test_builder_suppresses_restart_context_once_handle_is_ordinary_again_and_adds_two_small_quality_cues():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionResumeHandleDecay': {
            'sessionResumeHandleDecayState': 'merge_into_ordinary_scene_handle',
            'currentHandleHint': 'Question the archivist before the guards return',
        }
    }
    surface = _build_session_resume_context_fade(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_resume_handle_decay={
            'sessionResumeHandleDecayState': 'merge_into_ordinary_scene_handle',
            'currentHandleHint': 'Question the archivist before the guards return',
        },
        session_restart_contract={'sessionRestartState': 'resume_from_stop_point', 'resumeHandleHint': 'Question the archivist before the guards return'},
        session_pause_bookmark_handoff={'sessionPauseBookmarkHandoffState': 'current_handle_only', 'currentHandleHint': 'Question the archivist before the guards return'},
    )
    assert surface['sessionResumeContextFadeState'] == 'suppress_resume_context'
    assert surface['suppressResumeContextInMjOutput'] is True
    assert surface['allowOneAmbientContinuityCue'] is True
    assert surface['preferOneConcreteConsequenceCue'] is True


def test_builder_reaches_fully_ordinary_scene_after_suppression_has_already_happened():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionResumeContextFade': {
            'sessionResumeContextFadeState': 'suppress_resume_context',
            'currentHandleHint': 'Question the archivist before the guards return',
        }
    }
    surface = _build_session_resume_context_fade(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_resume_handle_decay={
            'sessionResumeHandleDecayState': 'fully_dissipated',
            'currentHandleHint': 'Question the archivist before the guards return',
        },
        session_restart_contract={'sessionRestartState': 'none'},
        session_pause_bookmark_handoff={'sessionPauseBookmarkHandoffState': 'current_handle_only', 'currentHandleHint': 'Question the archivist before the guards return'},
    )
    assert surface['sessionResumeContextFadeState'] == 'fully_ordinary_scene'
    assert surface['fullyClearResumeContext'] is True
    assert surface['doNotNameRestartAgain'] is True


def test_hidden_runtime_drops_restart_preserve_once_scene_is_ordinary_again():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionPauseBookmarkHandoff': {
            'sessionPauseBookmarkHandoffState': 'current_handle_only',
            'currentHandleHint': 'Question the archivist before the guards return',
        },
        'sessionResumeHandleDecay': {
            'sessionResumeHandleDecayState': 'merge_into_ordinary_scene_handle',
            'currentHandleHint': 'Question the archivist before the guards return',
        },
        'sessionRestartContract': {
            'sessionRestartState': 'resume_from_stop_point',
            'resumeHandleHint': 'Question the archivist before the guards return',
            'restartFromStopPoint': True,
            'recapMustStayLight': True,
            'recapShouldNameStopPoint': True,
        },
    }
    runtime = _build_gm_hidden_prep_runtime(state)
    fade = runtime['sessionResumeContextFade']
    contract = runtime['mjOutputContract']

    assert fade['sessionResumeContextFadeState'] in {'suppress_resume_context', 'fully_ordinary_scene'}
    assert contract['suppressResumeContextInMjOutput'] is True
    assert 'treat_the_scene_as_ordinary_now_not_as_still_restarting' in contract['mustPreserve']
    assert 'name_the_restart_again_after_the_scene_has_gone_ordinary' in contract['forbid']
    assert 'resume_from_the_last_clear_stop_point' not in contract['mustPreserve']
    assert 'keep_restart_recap_to_one_light_anchor' not in contract['mustPreserve']
