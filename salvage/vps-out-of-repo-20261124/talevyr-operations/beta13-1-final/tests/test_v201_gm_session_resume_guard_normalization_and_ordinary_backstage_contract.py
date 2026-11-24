from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.engine import (
    _build_gm_hidden_prep_runtime,
    _build_gm_system_prompt_kit,
    _build_session_resume_guard_normalization,
)
from branch_demo.generation_manifest import RUNTIME_MECHANISMS


def _base_state() -> dict:
    return {
        'turn': 18,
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


def test_prompt_kit_and_manifest_expose_v201_surface_and_rules():
    kit = _build_gm_system_prompt_kit(language='fr')
    assert 'sessionResumeGuardNormalizationRules' in kit
    assert any('garde-fous' in rule.lower() or 'restart' in rule.lower() for rule in kit['sessionResumeGuardNormalizationRules'])

    manifest_entry = next((row for row in RUNTIME_MECHANISMS if row.get('key') == 'gm_session_resume_guard_normalization_and_ordinary_backstage_contract'), None)
    assert manifest_entry is not None
    assert 'gmPrepRuntime.sessionResumeGuardNormalization' in manifest_entry.get('coreFields', [])


def test_builder_normalizes_restart_specific_guards_once_scene_is_stably_fully_ordinary():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionResumeContextFade': {
            'sessionResumeContextFadeState': 'fully_ordinary_scene',
        }
    }
    surface = _build_session_resume_guard_normalization(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_resume_context_fade={
            'sessionResumeContextFadeState': 'fully_ordinary_scene',
        },
        session_resume_handle_decay={
            'sessionResumeHandleDecayState': 'fully_dissipated',
        },
        session_restart_contract={'sessionRestartState': 'none'},
    )
    assert surface['sessionResumeGuardNormalizationState'] == 'normalize_restart_guards'
    assert surface['clearRestartSpecificGuards'] is True
    assert surface['clearPauseSpecificGuards'] is True
    assert surface['clearResumeHandleSpecificGuards'] is True
    assert surface['ordinaryBackstageAgain'] is True


def test_builder_reaches_fully_normalized_after_one_cleanup_beat():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionResumeGuardNormalization': {
            'sessionResumeGuardNormalizationState': 'normalize_restart_guards',
        }
    }
    surface = _build_session_resume_guard_normalization(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_resume_context_fade={
            'sessionResumeContextFadeState': 'fully_ordinary_scene',
        },
        session_resume_handle_decay={
            'sessionResumeHandleDecayState': 'fully_dissipated',
        },
        session_restart_contract={'sessionRestartState': 'none'},
    )
    assert surface['sessionResumeGuardNormalizationState'] == 'fully_normalized'
    assert surface['doNotKeepRestartGuardsByInertia'] is True


def test_hidden_runtime_clears_restart_only_guards_once_backstage_is_ordinary_again():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionResumeContextFade': {
            'sessionResumeContextFadeState': 'fully_ordinary_scene',
            'currentHandleHint': 'Question the archivist before the guards return',
        },
        'sessionResumeHandleDecay': {
            'sessionResumeHandleDecayState': 'fully_dissipated',
            'currentHandleHint': 'Question the archivist before the guards return',
        },
        'sessionPauseBookmarkHandoff': {
            'sessionPauseBookmarkHandoffState': 'current_handle_only',
            'currentHandleHint': 'Question the archivist before the guards return',
        },
        'sessionRestartContract': {
            'sessionRestartState': 'none',
            'resumeHandleHint': 'Question the archivist before the guards return',
        },
    }
    runtime = _build_gm_hidden_prep_runtime(state)
    normalization = runtime['sessionResumeGuardNormalization']
    contract = runtime['mjOutputContract']

    assert normalization['sessionResumeGuardNormalizationState'] in {'normalize_restart_guards', 'fully_normalized'}
    assert contract['ordinaryBackstageAgain'] is True
    assert 'treat_backstage_contract_as_fully_ordinary_again' in contract['mustPreserve']
    assert 'let_restart_specific_guardrails_linger_by_inertia' in contract['forbid']
    assert 'resume_from_the_last_clear_stop_point' not in contract['mustPreserve']
    assert 'keep_restart_recap_to_one_light_anchor' not in contract['mustPreserve']
    assert 'replay_the_paused_scene_from_the_beginning' not in contract['forbid']
    assert 'keep_calling_the_current_handle_a_resume_handle' not in contract['forbid']
    assert 'name_the_restart_again_after_the_scene_has_gone_ordinary' not in contract['forbid']
