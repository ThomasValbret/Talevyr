from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.engine import (
    _build_gm_hidden_prep_runtime,
    _build_gm_regie_memory,
    _build_gm_system_prompt_kit,
    _build_session_resume_memory_normalization,
)
from branch_demo.generation_manifest import RUNTIME_MECHANISMS


def _base_state() -> dict:
    return {
        'turn': 19,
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


def test_prompt_kit_and_manifest_expose_v203_surface_and_rules():
    kit = _build_gm_system_prompt_kit(language='fr')
    assert 'sessionResumeMemoryNormalizationRules' in kit
    assert any('mémoire' in rule.lower() or 'registre' in rule.lower() for rule in kit['sessionResumeMemoryNormalizationRules'])

    manifest_entry = next((row for row in RUNTIME_MECHANISMS if row.get('key') == 'gm_session_resume_memory_normalization_and_ordinary_regie_memory_merge'), None)
    assert manifest_entry is not None
    assert 'gmPrepRuntime.sessionResumeMemoryNormalization' in manifest_entry.get('coreFields', [])


def test_builder_merges_restart_memory_register_once_guard_cleanup_becomes_legitimate():
    state = _base_state()
    surface = _build_session_resume_memory_normalization(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_resume_guard_normalization={
            'sessionResumeGuardNormalizationState': 'normalize_restart_guards',
        },
        session_resume_context_fade={
            'sessionResumeContextFadeState': 'fully_ordinary_scene',
        },
    )
    assert surface['sessionResumeMemoryNormalizationState'] == 'merge_restart_memory_into_ordinary_regie_memory'
    assert surface['mergeRestartMemoryIntoOrdinaryRegieMemory'] is True
    assert surface['clearRestartMemoryRegister'] is True
    assert surface['ordinaryRegieMemoryAgain'] is True


def test_builder_reaches_fully_ordinary_regie_memory_after_one_merge_beat():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionResumeMemoryNormalization': {
            'sessionResumeMemoryNormalizationState': 'merge_restart_memory_into_ordinary_regie_memory',
        }
    }
    surface = _build_session_resume_memory_normalization(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_resume_guard_normalization={
            'sessionResumeGuardNormalizationState': 'fully_normalized',
        },
        session_resume_context_fade={
            'sessionResumeContextFadeState': 'fully_ordinary_scene',
        },
    )
    assert surface['sessionResumeMemoryNormalizationState'] == 'fully_ordinary_regie_memory'
    assert surface['doNotKeepRestartMemoryRegisterByInertia'] is True


def test_hidden_runtime_and_regie_memory_drop_restart_specific_memory_rows_once_scene_memory_is_ordinary_again():
    state = _base_state()
    state['gmRegieMemory'] = {
        'sessionResumeContextFade': {
            'sessionResumeContextFadeState': 'fully_ordinary_scene',
            'currentHandleHint': 'Question the archivist before the guards return',
        },
        'sessionResumeGuardNormalization': {
            'sessionResumeGuardNormalizationState': 'normalize_restart_guards',
            'sessionResumeGuardNormalizationReason': 'already ordinary backstage',
        },
        'sessionRestartContract': {
            'sessionRestartState': 'resume_from_stop_point',
            'resumeHandleHint': 'Question the archivist before the guards return',
            'summary': 'resume_from_stop_point/test',
            'sessionRestartDirective': 'resume_directly',
        },
        'sessionPauseResumeBookmark': {
            'sessionPauseResumeState': 'resume_from_mid_scene_bookmark',
            'summary': 'bookmark/test',
            'sessionPauseResumeDirective': 'resume_bookmark',
        },
        'sessionPauseBookmarkValidity': {
            'sessionPauseBookmarkValidityState': 'absorb_into_ordinary_restart',
            'summary': 'validity/test',
            'sessionPauseBookmarkValidityDirective': 'flatten',
        },
        'sessionPauseBookmarkHandoff': {
            'sessionPauseBookmarkHandoffState': 'current_handle_only',
            'currentHandleHint': 'Question the archivist before the guards return',
            'summary': 'handoff/test',
            'sessionPauseBookmarkHandoffDirective': 'handoff',
        },
        'sessionResumeHandleDecay': {
            'sessionResumeHandleDecayState': 'fully_dissipated',
            'currentHandleHint': 'Question the archivist before the guards return',
            'summary': 'handle/test',
            'sessionResumeHandleDecayDirective': 'merge',
        },
    }
    runtime = _build_gm_hidden_prep_runtime(state)
    memory_norm = runtime['sessionResumeMemoryNormalization']
    contract = runtime['mjOutputContract']

    assert memory_norm['sessionResumeMemoryNormalizationState'] == 'merge_restart_memory_into_ordinary_regie_memory'
    assert contract['mergeRestartMemoryIntoOrdinaryRegieMemory'] is True
    assert 'merge_restart_specific_regie_memory_back_into_ordinary_memory' in contract['mustPreserve']
    assert 'keep_a_restart_specific_memory_register_by_inertia' in contract['forbid']

    regie_memory = _build_gm_regie_memory({**state, 'gmPrepRuntime': runtime})
    assert regie_memory['sessionResumeMemoryNormalization']['sessionResumeMemoryNormalizationState'] in {
        'merge_restart_memory_into_ordinary_regie_memory',
        'fully_ordinary_regie_memory',
    }
    assert regie_memory['sessionRestartContract'] == {}
    assert regie_memory['sessionPauseResumeBookmark'] == {}
    assert regie_memory['sessionPauseBookmarkValidity'] == {}
    assert regie_memory['sessionPauseBookmarkHandoff'] == {}
    assert regie_memory['sessionResumeHandleDecay'] == {}
    assert regie_memory['sessionResumeContextFade'] == {}
    assert regie_memory['sessionResumeGuardNormalization'] == {}
    assert regie_memory['sessionRestartContractSummary'] == []
    assert regie_memory['sessionPauseResumeBookmarkSummary'] == []
    assert regie_memory['sessionResumeHandleDecaySummary'] == []
