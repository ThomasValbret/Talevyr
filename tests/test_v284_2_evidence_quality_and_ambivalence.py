from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_DB = Path('/tmp/graphwrite_rpg_v284_2_evidence.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

from branch_demo.canonical_consequences import apply_canonical_consequence
from branch_demo.character_development import character_development_prompt_frame, relationship_perspective
from branch_demo.character_evolution import character_evolution_projection
from branch_demo.temporal_memory import append_canonical_event, seed_initial_timeline
from db.database import init_db


@pytest.fixture(autouse=True)
def clean_db() -> None:
    TEST_DB.unlink(missing_ok=True)
    init_db()
    yield


def _state() -> dict:
    state = {
        'sessionId': 'v284-2-unit',
        'turn': 0,
        'runtimeTurnState': {'round': 1, 'actors': {}},
        'scene': {'id': 'scene_1', 'location': 'Archive', 'round': 1, 'status': 'active', 'progress': 0, 'threat': 0, 'clockTarget': 20},
        'actors': {
            'humans': [{'id': 'human_1', 'name': 'Alice', 'privateObjective': 'Survive.'}],
            'aiPlayers': [
                {'id': 'ai_bram', 'name': 'Bram', 'privateObjective': 'Protect the group.', 'relationshipArcSeeds': []},
                {'id': 'ai_sable', 'name': 'Sable', 'privateObjective': 'Reach the relic.', 'relationshipArcSeeds': []},
            ],
            'npcs': [{'id': 'npc_raider', 'name': 'Raider', 'role': 'enemy'}],
        },
        'config': {'characterEvolutionPolicy': {'mode': 'conservative_evidence'}},
        'characterControl': {'relationshipMap': []},
    }
    seed_initial_timeline(state)
    return state


def _round(state: dict, value: int) -> None:
    state['runtimeTurnState']['round'] = value
    state['scene']['round'] = value
    state['turn'] = value


def _relationship(state: dict, round_no: int, trust: int, source: str = 'episode') -> None:
    _round(state, round_no)
    apply_canonical_consequence(
        state,
        family='relationship',
        consequence_id='ai-bram-ai-sable',
        actor_id='ai_bram',
        target_actor_ids=['ai_sable'],
        data={
            'actorIds': ['ai_bram', 'ai_sable'],
            'perspectives': {
                'ai_bram': {'trust': trust, 'stance': 'warm' if trust > 1 else 'strained' if trust < -1 else 'working', 'source': source},
                'ai_sable': {'trust': 0, 'stance': 'working', 'source': source},
            },
            'trust': trust,
            'stance': 'warm' if trust > 1 else 'strained' if trust < -1 else 'working',
        },
        summary=f'Bram relationship trust={trust}',
        source=source,
    )


def test_v284_2_generic_failures_do_not_infer_psychology() -> None:
    state = _state()
    for round_no in (1, 2, 3, 4):
        _round(state, round_no)
        append_canonical_event(
            state,
            kind='action_resolved',
            summary=f'Bram fails attempt {round_no}.',
            actor_id='ai_bram',
            source='deterministic_resolution',
            details={'outcome': 'failure', 'actionKind': 'interact'},
        )
    evo = character_evolution_projection(state, 'ai_bram')
    assert evo['durableAdaptations'] == []
    assert evo['candidates'] == []


def test_v284_2_three_distinct_hostile_injury_incidents_can_consolidate_aversion() -> None:
    state = _state()
    for round_no, severity in ((1, 2), (2, 1), (3, 2)):
        _round(state, round_no)
        apply_canonical_consequence(
            state,
            family='injury',
            consequence_id=f'bram-raider-hit-{round_no}',
            actor_id='ai_bram',
            data={
                'actorId': 'ai_bram',
                'label': f'Raider wound {round_no}',
                'status': 'active',
                'severity': severity,
                'incidentId': f'raider-incident-{round_no}',
                'causedByActorId': 'npc_raider',
                'causeType': 'hostile_actor',
            },
            source='combat_resolution',
        )
    evo = character_evolution_projection(state, 'ai_bram')
    row = next(item for item in evo['durableAdaptations'] if item['kind'] == 'aversion' and item['targetActorId'] == 'npc_raider')
    assert row['status'] == 'consolidated'
    assert row['promotedBy'] == 'repeated_identified_hostile_injury'
    assert row['episodeCount'] == 3
    assert row['evidenceScore'] == 5
    assert row['evidenceQuality']['causalSpecificity'] == 'identified_hostile_actor'


def test_v284_2_unknown_or_accidental_injury_source_does_not_infer_aversion() -> None:
    state = _state()
    for round_no, cause_type in ((1, 'accident'), (2, 'unknown'), (3, 'accident')):
        _round(state, round_no)
        apply_canonical_consequence(
            state,
            family='injury',
            consequence_id=f'bram-accident-{round_no}',
            actor_id='ai_bram',
            data={
                'actorId': 'ai_bram', 'label': 'Accidental wound', 'status': 'active', 'severity': 3,
                'incidentId': f'accident-{round_no}', 'causedByActorId': 'npc_raider', 'causeType': cause_type,
            },
            source='combat_resolution',
        )
    evo = character_evolution_projection(state, 'ai_bram')
    assert not any(item['kind'] == 'aversion' and item.get('targetActorId') == 'npc_raider' for item in evo['durableAdaptations'] + evo['candidates'])


def test_v284_2_same_injury_incident_updated_many_times_counts_once() -> None:
    state = _state()
    for round_no, severity in ((1, 1), (2, 2), (3, 3)):
        _round(state, round_no)
        apply_canonical_consequence(
            state,
            family='injury',
            consequence_id='bram-one-raider-incident',
            actor_id='ai_bram',
            data={
                'actorId': 'ai_bram', 'label': 'Same wound worsening', 'status': 'active', 'severity': severity,
                'incidentId': 'single-incident', 'causedByActorId': 'npc_raider', 'causeType': 'hostile_actor',
            },
            source='combat_resolution',
        )
    evo = character_evolution_projection(state, 'ai_bram')
    assert not any(item['kind'] == 'aversion' and item.get('targetActorId') == 'npc_raider' for item in evo['durableAdaptations'] + evo['candidates'])


def test_v284_2_repeated_high_cost_support_can_consolidate_internalized_debt() -> None:
    state = _state()
    for round_no in (1, 2):
        _round(state, round_no)
        apply_canonical_consequence(
            state,
            family='commitment',
            consequence_id=f'alice-costly-aid-{round_no}',
            actor_id='human_1',
            target_actor_ids=['ai_bram'],
            data={
                'promisorActorId': 'human_1',
                'beneficiaryActorIds': ['ai_bram'],
                'text': f'Alice pays a serious cost to protect Bram {round_no}',
                'status': 'fulfilled',
                'costLevel': 'high',
                'costBearerActorId': 'human_1',
                'supportType': 'sacrifice',
                'supportEpisodeId': f'alice-sacrifice-{round_no}',
                'sacrifice': True,
            },
            source='deterministic_commitment_resolution',
        )
    evo = character_evolution_projection(state, 'ai_bram')
    debt = next(item for item in evo['durableAdaptations'] if item['kind'] == 'internalized_debt' and item['targetActorId'] == 'human_1')
    assert debt['status'] == 'consolidated'
    assert debt['promotedBy'] == 'repeated_costly_support'
    assert debt['episodeCount'] == 2
    assert debt['evidenceScore'] == 6
    # High-cost fulfilled commitments also move the beneficiary's trust faster
    # than a trivial one, but only on trusted canonical paths.
    assert relationship_perspective(state, 'ai_bram', 'human_1')['trust'] >= 4


def test_v284_2_routine_help_does_not_create_costly_support_debt() -> None:
    state = _state()
    for round_no in (1, 2, 3):
        _round(state, round_no)
        apply_canonical_consequence(
            state,
            family='commitment',
            consequence_id=f'alice-routine-help-{round_no}',
            actor_id='human_1',
            target_actor_ids=['ai_bram'],
            data={
                'promisorActorId': 'human_1', 'beneficiaryActorIds': ['ai_bram'],
                'text': 'Routine assistance', 'status': 'fulfilled',
                'costLevel': 'routine', 'costBearerActorId': 'human_1',
                'supportType': 'ordinary_help', 'supportEpisodeId': f'routine-{round_no}',
            },
            source='deterministic_commitment_resolution',
        )
    evo = character_evolution_projection(state, 'ai_bram')
    assert not any(item['kind'] == 'internalized_debt' and item.get('targetActorId') == 'human_1' for item in evo['durableAdaptations'] + evo['candidates'])


def test_v284_2_same_call_gm_cost_metadata_is_not_psychological_evidence() -> None:
    state = _state()
    for round_no in (1, 2, 3):
        _round(state, round_no)
        apply_canonical_consequence(
            state,
            family='commitment',
            consequence_id=f'gm-claimed-sacrifice-{round_no}',
            actor_id='human_1',
            target_actor_ids=['ai_bram'],
            data={
                'promisorActorId': 'human_1', 'beneficiaryActorIds': ['ai_bram'],
                'text': 'GM-claimed sacrifice', 'status': 'fulfilled', 'costLevel': 'extreme',
                'costBearerActorId': 'human_1', 'supportType': 'sacrifice', 'supportEpisodeId': f'gm-{round_no}', 'sacrifice': True,
            },
            source='gm_same_call_proposal',
        )
    evo = character_evolution_projection(state, 'ai_bram')
    assert not any(item['kind'] == 'internalized_debt' for item in evo['durableAdaptations'] + evo['candidates'])
    assert not any(item['kind'] in {'loyalty', 'aversion', 'ambivalence'} and item.get('targetActorId') == 'human_1' for item in evo['durableAdaptations'])
    # Cost bonus is also ignored on this untrusted path: three ordinary +1 trust
    # shifts are possible, but no self-declared +2 cost bonus is accepted.
    assert relationship_perspective(state, 'ai_bram', 'human_1')['trust'] == 3


def test_v284_2_oscillating_relationship_consolidates_ambivalence_not_both_extremes() -> None:
    state = _state()
    _relationship(state, 1, 0, source='character_frame')
    _relationship(state, 2, 2)
    _relationship(state, 3, -1)
    _relationship(state, 4, 1)
    _relationship(state, 5, 0)
    evo = character_evolution_projection(state, 'ai_bram')
    amb = next(item for item in evo['durableAdaptations'] if item['kind'] == 'ambivalence')
    assert amb['status'] == 'consolidated'
    assert amb['directionSwitches'] >= 3
    assert amb['positiveEvidenceScore'] >= 2
    assert amb['negativeEvidenceScore'] >= 2
    assert not any(item['kind'] in {'loyalty', 'aversion'} and item.get('targetActorId') == 'ai_sable' for item in evo['durableAdaptations'])
    frame = character_development_prompt_frame(state, 'ai_bram')
    assert 'ambivalent relationship toward Sable' in frame


def test_v284_2_ambivalence_can_be_challenged_by_later_sustained_direction() -> None:
    state = _state()
    _relationship(state, 1, 0, source='character_frame')
    _relationship(state, 2, 2)
    _relationship(state, 3, -1)
    _relationship(state, 4, 1)
    _relationship(state, 5, 0)
    _relationship(state, 6, 3)
    _relationship(state, 7, 4)
    evo = character_evolution_projection(state, 'ai_bram')
    amb = next(item for item in evo['durableAdaptations'] if item['kind'] == 'ambivalence')
    loyalty = next(item for item in evo['durableAdaptations'] if item['kind'] == 'loyalty' and item['targetActorId'] == 'ai_sable')
    assert amb['status'] == 'challenged'
    assert loyalty['status'] == 'consolidated'


def test_v284_2_explicit_episode_key_prevents_duplicate_records_from_faking_repetition() -> None:
    state = _state()
    for round_no in (1, 2, 3):
        _round(state, round_no)
        apply_canonical_consequence(
            state,
            family='clue',
            consequence_id=f'same-episode-{round_no}',
            actor_id='ai_bram',
            data={
                'label': f'One extended episode record {round_no}',
                'developmentSignals': [{
                    'actorId': 'ai_bram', 'kind': 'value_shift', 'subject': 'never leave anyone behind',
                    'salience': 'significant', 'weight': 1, 'episodeKey': 'single-rescue-episode',
                }],
            },
        )
    evo = character_evolution_projection(state, 'ai_bram')
    candidate = next(item for item in evo['candidates'] if item['kind'] == 'value_shift')
    assert candidate['episodeCount'] == 1
    assert candidate['status'] == 'forming'

    for round_no, episode in ((4, 'second-rescue'), (5, 'third-rescue')):
        _round(state, round_no)
        apply_canonical_consequence(
            state,
            family='clue',
            consequence_id=episode,
            actor_id='ai_bram',
            data={
                'label': episode,
                'developmentSignals': [{
                    'actorId': 'ai_bram', 'kind': 'value_shift', 'subject': 'never leave anyone behind',
                    'salience': 'significant', 'weight': 1, 'episodeKey': episode,
                }],
            },
        )
    evo2 = character_evolution_projection(state, 'ai_bram')
    durable = next(item for item in evo2['durableAdaptations'] if item['kind'] == 'value_shift')
    assert durable['episodeCount'] == 3
    assert durable['status'] == 'consolidated'
