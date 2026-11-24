from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from branch_demo.engine import _build_gm_hidden_prep_runtime, _build_gm_system_prompt_kit, _build_session_stop_authority
from branch_demo.generation_manifest import RUNTIME_MECHANISMS


def _base_state() -> dict:
    return {
        'turn': 9,
        'scene': {'status': 'active', 'objective': 'Reach the archive', 'danger': 'Guards approaching'},
        'meta': {'currentSaveSlot': 'camp_alpha_autosave'},
        'gmRegieMemory': {},
        'gmPrepRuntime': {},
        'worldMemory': {'currentSceneNo': 3},
        'preparedScenario': {'fronts': [], 'activeFront': {}, 'openThreads': []},
        'actors': {'players': [], 'aiPlayers': [], 'npcs': []},
        'history': [],
        'messages': [],
    }


def test_prompt_kit_and_manifest_expose_v195_surfaces():
    kit = _build_gm_system_prompt_kit(language='fr')
    assert 'sessionStopAuthorityRules' in kit
    assert any('arrêt de table' in rule.lower() or 'table' in rule.lower() for rule in kit['sessionStopAuthorityRules'])

    state = _base_state()
    state['meta']['tableStopSignal'] = {'requested': True, 'reason': 'fatigue'}
    runtime = _build_gm_hidden_prep_runtime(state)
    assert runtime['sessionStopAuthority']['sessionStopAuthorityState'] == 'table_stop'

    manifest_entry = next((row for row in RUNTIME_MECHANISMS if row.get('key') == 'gm_session_stop_authority_table_pause_and_in_state_save'), None)
    assert manifest_entry is not None
    assert 'gmPrepRuntime.sessionStopAuthority' in manifest_entry.get('coreFields', [])


def test_table_stop_mid_scene_preserves_state_without_fake_resolution():
    state = _base_state()
    state['meta']['tableStopSignal'] = {'requested': True, 'reason': 'fatigue', 'saveRequested': True, 'note': 'pause fatigue'}

    runtime = _build_gm_hidden_prep_runtime(state)
    closure = runtime['sessionClosureDiscipline']
    authority = runtime['sessionStopAuthority']
    policy = runtime['interventionPolicy']
    contract = runtime['mjOutputContract']

    assert closure['sessionClosureState'] == 'continue_play'
    assert authority['sessionStopAuthorityState'] == 'table_stop'
    assert authority['sessionStopAuthoritySource'] == 'table_fatigue'
    assert authority['saveSnapshotPossible'] is True
    assert authority['saveSnapshotRecommended'] is True
    assert authority['preserveCurrentStateAsStopPoint'] is True
    assert authority['doNotPretendSceneResolved'] is True

    assert policy['sessionStopAuthorityState'] == 'table_stop'
    assert policy['preserveCurrentStateAsStopPoint'] is True
    assert contract['sessionStopAuthorityState'] == 'table_stop'
    assert contract['saveSnapshotRecommended'] is True
    assert contract['saveSnapshotSlotName'] == 'camp_alpha_autosave'

    assert 'name_this_as_a_table_stop_not_a_fictional_resolution' in contract['mustPreserve']
    assert 'offer_or_confirm_a_save_in_the_current_slot' in contract['mustPreserve']
    assert 'pretend_the_scene_has_been_fictionally_resolved_if_it_has_not' in contract['forbid']
    assert 'turn_a_table_stop_into_an_adventure_epilogue' in contract['forbid']


def test_fiction_stop_remains_fiction_stop_not_table_pause():
    state = _base_state()
    state['scene']['status'] = 'resolved'
    runtime = _build_gm_hidden_prep_runtime(state)
    authority = runtime['sessionStopAuthority']
    contract = runtime['mjOutputContract']

    assert authority['sessionStopAuthorityState'] == 'fiction_stop'
    assert authority['sessionStopAuthoritySource'] == 'fiction_session_soft_close'
    assert 'treat_this_stop_as_fiction_driven_not_as_a_table_pause' in contract['mustPreserve']
    assert 'name_this_as_a_table_stop_not_a_fictional_resolution' not in contract['mustPreserve']


def test_builder_table_stop_authority_surface_directly():
    state = _base_state()
    state['meta']['tableStopSignal'] = {'requested': True, 'reason': 'timebox'}
    surface = _build_session_stop_authority(
        state=state,
        runtime_capability_profile={'regieMode': 'sober'},
        scene_transition_discipline={'transitionKind': 'continue_same_scene'},
        session_closure_discipline={'sessionClosureState': 'continue_play', 'sceneClosureReady': False},
    )
    assert surface['sessionStopAuthorityState'] == 'table_stop'
    assert surface['sessionStopAuthoritySource'] == 'table_timebox'
    assert surface['stopPointKind'] == 'paused_in_state'
    assert surface['saveSnapshotSlotName'] == 'camp_alpha_autosave'
