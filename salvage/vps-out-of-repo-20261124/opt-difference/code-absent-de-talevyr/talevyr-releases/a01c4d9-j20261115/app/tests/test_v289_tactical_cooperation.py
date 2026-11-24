from __future__ import annotations

import os
import sys
from pathlib import Path
from copy import deepcopy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_DB = Path('/tmp/graphwrite_rpg_v289.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

import branch_demo.engine as engine
from branch_demo.rule_systems import rule_system_contract
from branch_demo.tactical_cooperation import (
    apply_cooperation_proposal,
    apply_edge_to_roll,
    cooperation_proposal,
    grant_edge,
    peek_edges,
)
from db.database import init_db


def _state(*, ruleset_id: str = 'graphwrite_adventure'):
    TEST_DB.unlink(missing_ok=True)
    init_db()
    payload = {
        'campaignName': 'v289 tactical cooperation',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'economy'},
        'rulesetId': ruleset_id,
        'worldId': 'sunfall_realms_high_fantasy',
        'language': 'fr',
        'seed': 289,
        'customPromptBundle': {'sceneStats': {'clockTarget': 30}},
        'aiCharacterRoster': [
            {'id': 'ai_bram', 'name': 'Bram', 'role': 'shield-bearer'},
            {'id': 'ai_sable', 'name': 'Sable', 'role': 'scout'},
        ],
    }
    return engine.create_game_session(payload)['state']


def test_v289_adventure_contract_declares_bounded_tactical_cooperation():
    contract = rule_system_contract('graphwrite_adventure')
    coop = contract['cooperation']
    assert coop['model'] == 'temporary_edges'
    assert coop['edgeScale']['major'] == 2
    assert coop['edgeScale']['stackCap'] == 3
    assert 'protect' in coop and 'assist' in coop


def test_v289_freeform_keeps_cooperation_fiction_first():
    contract = rule_system_contract('graphwrite_freeform')
    assert contract['cooperation']['model'] == 'fiction_first'


def test_v289_assist_grants_plus_two_to_target_next_check():
    state = _state()
    proposal = cooperation_proposal(action_kind='assist', outcome='automatic action', actor_id='ai_bram', target_actor_id='ai_sable', round_no=1)
    edge = apply_cooperation_proposal(state, proposal=proposal, source_actor_id='ai_bram', source_action='assist', round_no=1)
    assert edge['bonus'] == 2
    frame = peek_edges(state, actor_id='ai_sable', action_kind='search', round_no=1)
    assert frame['bonus'] == 2
    assert frame['advantageState'] == 'advantage'
    assert 'assisted' in frame['labels']


def test_v289_protect_only_applies_to_defense_or_resist():
    state = _state()
    proposal = cooperation_proposal(action_kind='protect', outcome='success', actor_id='ai_bram', target_actor_id='ai_sable', round_no=1)
    apply_cooperation_proposal(state, proposal=proposal, source_actor_id='ai_bram', source_action='protect', round_no=1)
    assert peek_edges(state, actor_id='ai_sable', action_kind='attack', round_no=1)['bonus'] == 0
    assert peek_edges(state, actor_id='ai_sable', action_kind='resist', round_no=1)['bonus'] == 2
    assert peek_edges(state, actor_id='ai_sable', action_kind='defend', round_no=1)['bonus'] == 2


def test_v289_positions_create_advantage_or_disadvantage_without_unbounded_stacking():
    state = _state()
    for _ in range(3):
        grant_edge(state, target_actor_id='ai_sable', source_actor_id='ai_bram', kind='assist', label='assist', bonus=2, applies_to=['attack'], round_no=1)
    frame = peek_edges(state, actor_id='ai_sable', action_kind='attack', round_no=1)
    assert frame['rawBonus'] == 6
    assert frame['bonus'] == 3
    disadvantage = cooperation_proposal(action_kind='maneuver', outcome='mishap', actor_id='ai_bram', target_actor_id='', round_no=1)
    apply_cooperation_proposal(state, proposal=disadvantage, source_actor_id='ai_bram', source_action='maneuver', round_no=1)
    assert peek_edges(state, actor_id='ai_bram', action_kind='attack', round_no=1)['bonus'] == -2


def test_v289_edge_changes_reference_roll_transparently():
    state = _state()
    grant_edge(state, target_actor_id='ai_sable', source_actor_id='ai_bram', kind='assist', label='assisted', bonus=2, applies_to=['attack'], round_no=1)
    sable = engine._get_actor_by_id(state, 'ai_sable')
    resolution = engine._resolve_turn(state, actor=sable, text='attack', requested_roll={'formula': '1d20+0'}, action_kind_hint='attack')
    assert resolution.roll
    assert resolution.roll['tacticalModifier'] == 2
    assert resolution.roll['tacticalAdvantageState'] == 'advantage'
    assert 'assisted' in resolution.roll['tacticalEdgeLabels']


def test_v289_gm_prompt_explains_tactical_edge_and_cooperation_proposal():
    state = _state()
    bram = engine._get_actor_by_id(state, 'ai_bram')
    resolution = engine.TurnResolution(
        action_kind='protect', roll={'formula': '1d20+2', 'total': 14, 'modifier': 2, 'tacticalModifier': 2, 'tacticalAdvantageState': 'advantage', 'tacticalEdgeIds': ['edge_x'], 'tacticalEdgeLabels': ['assisted']},
        progress_delta=1, threat_delta=0, outcome='success', guidance='Protect Sable.',
        details={'tacticalCooperationProposal': {'label': 'protected', 'bonus': 2, 'targetActorId': 'ai_sable', 'appliesTo': ['resist', 'defend']}},
    )
    prompt = engine._llm_user_prompt(state, actor=bram, actor_name='Bram', action_text='Je protège Sable.', resolution=resolution)
    assert 'Tactical cooperation on this check' in prompt
    assert 'assisted' in prompt
    assert 'create temporary edge: protected' in prompt


def test_v289_player_view_exposes_only_current_actor_tactical_edges():
    state = _state()
    sid = state['sessionId']
    human_id = state['actors']['humans'][0]['id']
    grant_edge(state, target_actor_id=human_id, source_actor_id='ai_bram', kind='protect', label='protected', bonus=2, applies_to=['resist'], round_no=1)
    # Persist the modified state for the public view.
    engine._sessions_api().update_session_workspace_state(sid, __import__('json').dumps(state))
    view = engine.get_game_view(sid, actor_id=human_id)
    assert view['view']['tacticalEdges']
    assert view['view']['tacticalEdges'][0]['label'] == 'protected'
    assert 'edgesByActorId' not in str(view['view'])


def test_v289_resolved_assist_is_committed_as_tactical_edge_without_extra_model_call(monkeypatch):
    state = _state()
    before_runtime = deepcopy(state.get('generationCostRuntime') or {})
    monkeypatch.setattr(
        engine,
        '_produce_gm_response_with_ruling',
        lambda state, *, actor, actor_name, action_text, resolution, deterministic_exposition_available: (
            'Bram cale la dalle avec son épaule et laisse Sable travailler.',
            'director_stack:gm_presenter',
            {'valid': True, 'mode': 'accept', 'adapted': False, 'outcome': resolution.outcome, 'progressDelta': resolution.progress_delta, 'threatDelta': resolution.threat_delta, 'reason': 'accepted'},
        ),
    )
    engine._apply_action_resolution(
        state,
        actor_id='ai_bram',
        text='Bram aide Sable à maintenir la dalle.',
        requested_roll=None,
        explicit_action_id='assist',
        target_actor_id='ai_sable',
        legality={'actionId': 'assist', 'label': 'Assist', 'legal': True},
    )
    coop = state['lastResolution']['tacticalCooperation']
    assert coop['targetActorId'] == 'ai_sable'
    assert coop['bonus'] == 2
    assert peek_edges(state, actor_id='ai_sable', action_kind='study', round_no=int(state['scene']['round']))['bonus'] == 2
    # The tactical layer itself never reserves a provider call.
    assert int(((state.get('generationCostRuntime') or {}).get('live') or {}).get('totalCalls') or 0) == int((before_runtime.get('live') or {}).get('totalCalls') or 0)
