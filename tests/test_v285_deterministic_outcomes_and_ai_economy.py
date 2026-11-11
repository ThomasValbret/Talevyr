from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_DB = Path('/tmp/graphwrite_rpg_v285_deterministic.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

import branch_demo.engine as engine
from branch_demo.character_evolution import character_evolution_projection
from branch_demo.deterministic_outcomes import gm_generation_decision
from branch_demo.generation_cost import generation_cost_summary
from branch_demo.runtime_kernel import open_reaction_window
from db.database import init_db


@pytest.fixture(autouse=True)
def clean_db() -> None:
    TEST_DB.unlink(missing_ok=True)
    init_db()
    yield


def _session(profile: str = 'balanced', *, human_players: int = 1, ai_players: int = 1) -> dict:
    return engine.create_game_session({
        'campaignName': f'v285 {profile}',
        'humanPlayers': human_players,
        'aiPlayers': ai_players,
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': profile},
        # v285 contract is preserved explicitly as a legacy economy mode after v286
        # moved the product default back to narrative-first adjudication.
        'behaviorPolicy': {'adjudicationMode': 'deterministic_local_legacy'},
        'customPromptBundle': {'sceneStats': {'clockTarget': 20}},
        'seed': 285,
    })


def _resolution(kind: str, outcome: str, *, guidance: str = 'Mechanical outcome is already known.') -> engine.TurnResolution:
    return engine.TurnResolution(action_kind=kind, roll={'formula': '1d20', 'total': 15}, progress_delta=1, threat_delta=0, outcome=outcome, guidance=guidance)


def test_v285_economy_skips_gm_provider_for_known_mechanical_outcome() -> None:
    state = _session('economy')['state']
    human = state['actors']['humans'][0]
    calls: list[str] = []

    def fake_provider(**kwargs):
        calls.append(str(kwargs.get('user_prompt') or ''))
        return {'text': 'SHOULD NOT BE CALLED', 'provider': 'qa', 'model': 'qa'}

    with patch.object(engine, 'call_chat_provider', fake_provider):
        text, source = engine._produce_gm_response(state, actor=human, actor_name=human['name'], action_text='Je tiens la porte.', resolution=_resolution('resist', 'success'))

    assert calls == []
    assert source == 'deterministic_outcome_local'
    assert 'resist' in text.lower()
    cost = generation_cost_summary(state)
    assert cost['usage']['live']['calls'] == 0
    assert cost['usage']['live']['avoidedCalls'] == 1
    assert cost['usage']['live']['avoidedTokenCeiling'] > 0


def test_v285_balanced_skips_routine_mechanics_but_keeps_semantic_search() -> None:
    state = _session('balanced')['state']
    human = state['actors']['humans'][0]
    calls: list[str] = []

    def fake_provider(**kwargs):
        calls.append(str(kwargs.get('user_prompt') or ''))
        return {'text': 'Le MJ enrichit la découverte.', 'provider': 'qa', 'model': 'qa'}

    with patch.object(engine, 'call_chat_provider', fake_provider):
        _, resist_source = engine._produce_gm_response(state, actor=human, actor_name=human['name'], action_text='Je tiens.', resolution=_resolution('resist', 'success'))
        search_text, search_source = engine._produce_gm_response(state, actor=human, actor_name=human['name'], action_text='Je fouille les archives.', resolution=_resolution('search', 'success'))

    assert resist_source == 'deterministic_outcome_local'
    assert len(calls) == 1
    assert 'Le MJ enrichit' in search_text
    assert search_source.startswith('director_stack:')
    cost = generation_cost_summary(state)
    assert cost['usage']['live']['avoidedCalls'] == 1
    assert cost['usage']['live']['calls'] == 1


def test_v285_balanced_keeps_failure_enrichment_and_rich_keeps_all_gm_generation() -> None:
    balanced = _session('balanced')['state']
    rich = _session('rich')['state']
    human_b = balanced['actors']['humans'][0]
    human_r = rich['actors']['humans'][0]
    calls: list[str] = []

    def fake_provider(**kwargs):
        calls.append(str(kwargs.get('user_prompt') or ''))
        return {'text': 'Le monde accuse le coup.', 'provider': 'qa', 'model': 'qa'}

    with patch.object(engine, 'call_chat_provider', fake_provider):
        _, balanced_source = engine._produce_gm_response(balanced, actor=human_b, actor_name=human_b['name'], action_text='Je force.', resolution=_resolution('force', 'failure'))
        _, rich_source = engine._produce_gm_response(rich, actor=human_r, actor_name=human_r['name'], action_text='Je tiens.', resolution=_resolution('resist', 'success'))

    assert len(calls) == 2
    assert balanced_source.startswith('director_stack:')
    assert rich_source.startswith('director_stack:')


def test_v285_freeform_still_requires_semantic_generation_even_in_economy() -> None:
    state = _session('economy')['state']
    decision = gm_generation_decision(state, action_kind='freeform', outcome='freeform')
    assert decision['useProvider'] is True
    assert decision['reason'] == 'freeform_requires_semantic_resolution'


def test_v285_deterministic_bridge_is_not_appended_as_duplicate_public_gm_message() -> None:
    state = _session('economy')['state']
    human = state['actors']['humans'][0]
    before = len(state.get('history') or [])
    engine._append_scene_outputs(
        state,
        actor=human,
        gm_text='internal deterministic bridge',
        gm_source='deterministic_outcome_local',
        companion_effect=None,
        npc_effect=None,
        resolution=_resolution('resist', 'success'),
    )
    added = (state.get('history') or [])[before:]
    assert not any(row.get('text') == 'internal deterministic bridge' for row in added)


def test_v285_failed_reaction_to_known_attack_records_causal_hostile_injury() -> None:
    created = _session('economy', human_players=1, ai_players=1)
    state = created['state']
    session_id = created['sessionId']
    human = state['actors']['humans'][0]
    attacker = state['actors']['aiPlayers'][0]

    turn_state = state['runtimeTurnState']
    # Human reacts to a known attack by the AI actor.  This path genuinely knows
    # the source actor; it is therefore safe to attribute the resulting harm.
    turn_state['actors'][human['id']]['currentBudgets']['reactions'] = 1
    turn_state = open_reaction_window(
        turn_state,
        source_actor_id=attacker['id'],
        eligible_actor_ids=[human['id']],
        trigger='attack',
        reason='success',
    )
    state['runtimeTurnState'] = turn_state
    state['scene']['reactionWindow'] = engine._reaction_window_from_turn_state(turn_state)
    engine._sessions_api().update_session_workspace_state(session_id, json.dumps(state))

    failed = engine.TurnResolution(action_kind='resist', roll={'formula': '1d20', 'total': 2}, progress_delta=0, threat_delta=1, outcome='failure', guidance='The reaction fails.')
    with patch.object(engine, '_resolve_turn', return_value=failed), patch.object(engine, 'call_chat_provider') as provider:
        provider.side_effect = AssertionError('economy deterministic reaction should not call provider')
        result = engine.submit_reaction(session_id, {'actorId': human['id'], 'text': 'Je tente d’esquiver.'})

    new_state = result['state']
    records = ((new_state.get('canonicalConsequenceLedger') or {}).get('records') or {})
    incidents = [row for row in records.values() if isinstance(row, dict) and row.get('family') == 'injury' and (row.get('value') or {}).get('incidentId')]
    assert incidents
    latest = max(incidents, key=lambda row: int(row.get('eventSeq') or 0))
    data = latest['value']
    assert data['causedByActorId'] == attacker['id']
    assert data['causeType'] == 'hostile_actor'
    assert data['incidentId'].startswith(f'reaction-{attacker["id"]}-{human["id"]}-')


def test_v285_non_attack_reaction_does_not_invent_hostile_cause() -> None:
    created = _session('economy', human_players=1, ai_players=1)
    state = created['state']
    session_id = created['sessionId']
    human = state['actors']['humans'][0]
    source = state['actors']['aiPlayers'][0]
    turn_state = state['runtimeTurnState']
    turn_state['actors'][human['id']]['currentBudgets']['reactions'] = 1
    turn_state = open_reaction_window(turn_state, source_actor_id=source['id'], eligible_actor_ids=[human['id']], trigger='parley', reason='failure')
    state['runtimeTurnState'] = turn_state
    state['scene']['reactionWindow'] = engine._reaction_window_from_turn_state(turn_state)
    engine._sessions_api().update_session_workspace_state(session_id, json.dumps(state))
    failed = engine.TurnResolution(action_kind='resist', roll={'formula': '1d20', 'total': 2}, progress_delta=0, threat_delta=1, outcome='failure', guidance='The reaction fails.')
    with patch.object(engine, '_resolve_turn', return_value=failed), patch.object(engine, 'call_chat_provider') as provider:
        provider.side_effect = AssertionError('economy deterministic reaction should not call provider')
        result = engine.submit_reaction(session_id, {'actorId': human['id'], 'text': 'Je résiste.'})
    records = ((result['state'].get('canonicalConsequenceLedger') or {}).get('records') or {})
    incidents = [row for row in records.values() if isinstance(row, dict) and row.get('family') == 'injury' and (row.get('value') or {}).get('incidentId')]
    latest = max(incidents, key=lambda row: int(row.get('eventSeq') or 0))
    assert latest['value']['causedByActorId'] == ''
    assert latest['value']['causeType'] == 'hazard'


def test_v285_economy_keeps_semantic_search_generation() -> None:
    state = _session('economy')['state']
    human = state['actors']['humans'][0]
    calls: list[str] = []

    def fake_provider(**kwargs):
        calls.append(str(kwargs.get('user_prompt') or ''))
        return {'text': 'Sous les dossiers, un nom revient trois fois.', 'provider': 'qa', 'model': 'qa'}

    with patch.object(engine, 'call_chat_provider', fake_provider):
        text, source = engine._produce_gm_response(
            state, actor=human, actor_name=human['name'], action_text='Je fouille les archives.',
            resolution=_resolution('search', 'success'),
        )
    assert len(calls) == 1
    assert source.startswith('director_stack:')
    assert 'nom revient' in text


def test_v285_generation_runtime_v1_migration_preserves_consumption() -> None:
    state = _session('balanced')['state']
    state['generationCostRuntime'] = {
        'version': 'generation_cost_runtime_v1',
        'preGame': {'calls': 2, 'requestedTokens': 1500},
        'live': {
            'calls': 7, 'requestedTokens': 2900,
            'byTurn': {'r1:t4': {'calls': 2, 'requestedTokens': 700}},
            'byRound': {'r1': {'calls': 7, 'requestedTokens': 2900}},
        },
        'records': [{'phase': 'live', 'role': 'gm_presenter'}],
    }
    cost = generation_cost_summary(state)
    assert cost['usage']['preGame']['calls'] == 2
    assert cost['usage']['preGame']['requestedTokens'] == 1500
    assert cost['usage']['live']['calls'] == 7
    assert cost['usage']['live']['requestedTokens'] == 2900
    assert cost['usage']['live']['avoidedCalls'] == 0
    assert state['generationCostRuntime']['version'] == 'generation_cost_runtime_v2'


def test_v285_economy_reaction_emits_local_public_exposition() -> None:
    created = _session('economy', human_players=1, ai_players=1)
    state = created['state']
    session_id = created['sessionId']
    human = state['actors']['humans'][0]
    source = state['actors']['aiPlayers'][0]
    turn_state = state['runtimeTurnState']
    turn_state['actors'][human['id']]['currentBudgets']['reactions'] = 1
    turn_state = open_reaction_window(turn_state, source_actor_id=source['id'], eligible_actor_ids=[human['id']], trigger='attack', reason='success')
    state['runtimeTurnState'] = turn_state
    state['scene']['reactionWindow'] = engine._reaction_window_from_turn_state(turn_state)
    engine._sessions_api().update_session_workspace_state(session_id, json.dumps(state))
    success = engine.TurnResolution(action_kind='resist', roll={'formula': '1d20', 'total': 18}, progress_delta=0, threat_delta=0, outcome='success', guidance='The reaction holds.')
    with patch.object(engine, '_resolve_turn', return_value=success), patch.object(engine, 'call_chat_provider') as provider:
        provider.side_effect = AssertionError('provider must be skipped')
        result = engine.submit_reaction(session_id, {'actorId': human['id'], 'text': 'Je pare.'})
    rows = [row for row in result['state']['history'] if str(row.get('source') or '') == 'deterministic_reaction_exposition']
    assert rows
    assert 'Réaction' in rows[-1]['text'] or 'Reaction' in rows[-1]['text']
    assert generation_cost_summary(result['state'])['usage']['live']['avoidedCalls'] >= 1
