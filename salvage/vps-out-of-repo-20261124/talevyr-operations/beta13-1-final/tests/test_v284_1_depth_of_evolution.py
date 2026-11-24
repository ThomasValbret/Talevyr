from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_DB = Path('/tmp/graphwrite_rpg_v284_1_depth.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

import branch_demo.engine as engine
from branch_demo.canonical_consequences import apply_canonical_consequence, process_gm_consequence_proposals
from branch_demo.character_development import character_development_projection, character_development_prompt_frame
from branch_demo.character_evolution import (
    character_evolution_projection,
    ensure_character_evolution_runtime,
    normalize_development_signals,
)
from branch_demo.temporal_memory import seed_initial_timeline
from db.database import init_db


@pytest.fixture(autouse=True)
def clean_db() -> None:
    TEST_DB.unlink(missing_ok=True)
    init_db()
    yield


def _state() -> dict:
    state = {
        'sessionId': 'v284-1-unit',
        'turn': 0,
        'runtimeTurnState': {'round': 1, 'actors': {}},
        'scene': {'id': 'scene_1', 'location': 'Archive', 'round': 1, 'status': 'active', 'progress': 0, 'threat': 0, 'clockTarget': 12},
        'actors': {
            'humans': [{'id': 'human_1', 'name': 'Alice', 'privateObjective': 'Survive the archive.'}],
            'aiPlayers': [
                {'id': 'ai_bram', 'name': 'Bram', 'privateObjective': 'Reach the archive without losing the group.', 'relationshipArcSeeds': []},
                {'id': 'ai_sable', 'name': 'Sable', 'privateObjective': 'Reach the relic first.', 'relationshipArcSeeds': []},
            ],
            'npcs': [],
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


def _relationship(state: dict, *, round_no: int, bram_trust: int, sable_trust: int = 0, source: str = 'test_episode') -> None:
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
                'ai_bram': {'trust': bram_trust, 'stance': 'warm' if bram_trust > 0 else 'strained' if bram_trust < 0 else 'working', 'source': source},
                'ai_sable': {'trust': sable_trust, 'stance': 'working', 'source': source},
            },
            'trust': bram_trust,
            'stance': 'warm' if bram_trust > 0 else 'strained' if bram_trust < 0 else 'working',
        },
        summary=f'Relationship episode r{round_no}',
    )


def test_v284_1_temporary_injury_stays_temporary_without_development_evidence() -> None:
    state = _state()
    apply_canonical_consequence(
        state,
        family='injury',
        consequence_id='bram-health',
        actor_id='ai_bram',
        data={'actorId': 'ai_bram', 'label': 'Cracked ribs', 'status': 'active', 'harm': 2, 'severity': 2},
    )
    dev = character_development_projection(state, 'ai_bram')
    evo = character_evolution_projection(state, 'ai_bram')
    assert dev['dominantGoal']['goalKind'] == 'injury_pressure'
    assert evo['durableAdaptations'] == []
    assert evo['candidates'] == []


def test_v284_1_repeated_directional_relationship_history_consolidates_loyalty() -> None:
    state = _state()
    _relationship(state, round_no=1, bram_trust=0, source='character_frame')
    _relationship(state, round_no=2, bram_trust=2)
    _relationship(state, round_no=3, bram_trust=3)
    evo = character_evolution_projection(state, 'ai_bram')
    loyalty = next(row for row in evo['durableAdaptations'] if row['kind'] == 'loyalty')
    assert loyalty['targetActorId'] == 'ai_sable'
    assert loyalty['status'] == 'consolidated'
    assert loyalty['evidenceCount'] == 2
    assert loyalty['distinctRounds'] == 2
    assert loyalty['evidenceScore'] >= 3


def test_v284_1_repeated_negative_relationship_history_consolidates_aversion_and_can_be_challenged() -> None:
    state = _state()
    _relationship(state, round_no=1, bram_trust=0, source='character_frame')
    _relationship(state, round_no=2, bram_trust=-2)
    _relationship(state, round_no=3, bram_trust=-3)
    evo = character_evolution_projection(state, 'ai_bram')
    aversion = next(row for row in evo['durableAdaptations'] if row['kind'] == 'aversion')
    assert aversion['status'] == 'consolidated'
    _relationship(state, round_no=4, bram_trust=0, source='repair_episode')
    evo2 = character_evolution_projection(state, 'ai_bram')
    aversion2 = next(row for row in evo2['durableAdaptations'] if row['kind'] == 'aversion')
    assert aversion2['status'] == 'challenged'


def test_v284_1_one_major_explicit_canonical_signal_can_consolidate_an_aversion() -> None:
    state = _state()
    _round(state, 2)
    result = apply_canonical_consequence(
        state,
        family='injury',
        consequence_id='bram-fire-trauma',
        actor_id='ai_bram',
        data={
            'actorId': 'ai_bram',
            'label': 'Severe burn',
            'status': 'active',
            'harm': 3,
            'severity': 3,
            'developmentSignals': [{
                'actorId': 'ai_bram',
                'kind': 'aversion',
                'subject': 'underground fire',
                'salience': 'major',
                'weight': 1,
                'durableHint': True,
                'note': 'A severe canonical burn makes open underground flame a durable concern.',
            }],
        },
    )
    assert result['event']['details']['developmentSignals'][0]['kind'] == 'aversion'
    evo = character_evolution_projection(state, 'ai_bram')
    row = next(item for item in evo['durableAdaptations'] if item['kind'] == 'aversion' and item['subject'] == 'underground fire')
    assert row['promotedBy'] == 'major_canonical_event'
    assert row['evidenceCount'] == 1


def test_v284_1_repetition_can_consolidate_internalized_debt_without_major_event() -> None:
    state = _state()
    for round_no in (1, 2, 3):
        _round(state, round_no)
        apply_canonical_consequence(
            state,
            family='commitment',
            consequence_id=f'alice-aid-{round_no}',
            actor_id='human_1',
            target_actor_ids=['ai_bram'],
            data={
                'promisorActorId': 'human_1',
                'beneficiaryActorIds': ['ai_bram'],
                'text': f'Alice helps Bram episode {round_no}',
                'status': 'fulfilled',
                'developmentSignals': [{
                    'actorId': 'ai_bram',
                    'kind': 'internalized_debt',
                    'targetActorId': 'human_1',
                    'subject': 'Alice',
                    'salience': 'significant',
                    'weight': 1,
                    'durableHint': False,
                }],
            },
        )
    evo = character_evolution_projection(state, 'ai_bram')
    debt = next(row for row in evo['durableAdaptations'] if row['kind'] == 'internalized_debt')
    assert debt['status'] == 'consolidated'
    assert debt['promotedBy'] == 'repeated_canonical_evidence'
    assert debt['evidenceCount'] == 3
    assert debt['distinctRounds'] == 3


def test_v284_1_goal_abandonment_requires_explicit_major_canonical_evidence() -> None:
    state = _state()
    # Unrelated repeated events do not infer abandonment from non-pursuit.
    for round_no in (1, 2, 3, 4):
        _round(state, round_no)
        apply_canonical_consequence(
            state,
            family='clue',
            consequence_id=f'clue-{round_no}',
            data={'label': f'Unrelated clue {round_no}', 'status': 'discovered'},
        )
    assert character_evolution_projection(state, 'ai_bram')['baselineGoalState']['status'] == 'active'
    assert character_development_projection(state, 'ai_bram')['dominantGoal']['goalKind'] == 'baseline_goal'

    _round(state, 5)
    apply_canonical_consequence(
        state,
        family='location_state',
        consequence_id='archive-destroyed',
        actor_id='ai_bram',
        data={
            'locationId': 'archive',
            'accessible': False,
            'condition': 'destroyed',
            'developmentSignals': [{
                'actorId': 'ai_bram',
                'kind': 'goal_revision',
                'operation': 'replace_baseline',
                'replacementText': 'Get the survivors safely back to the city.',
                'salience': 'transformative',
                'weight': 1,
                'durableHint': True,
                'note': 'The archive is gone; the prior baseline objective is no longer actionable.',
            }],
        },
    )
    evo = character_evolution_projection(state, 'ai_bram')
    dev = character_development_projection(state, 'ai_bram')
    assert evo['baselineGoalState']['status'] == 'replaced'
    assert evo['baselineGoalState']['replacementText'] == 'Get the survivors safely back to the city.'
    assert dev['baselineObjective'] == 'Reach the archive without losing the group.'
    assert dev['dominantGoal']['goalKind'] == 'adopted_goal'
    assert 'survivors' in dev['dominantGoal']['text'].lower()


def test_v284_1_explicit_challenge_and_retire_do_not_erase_history() -> None:
    state = _state()
    for round_no in (1, 2, 3):
        _round(state, round_no)
        apply_canonical_consequence(
            state,
            family='clue',
            consequence_id=f'fire-{round_no}',
            actor_id='ai_bram',
            data={
                'label': f'Fire episode {round_no}',
                'developmentSignals': [{
                    'actorId': 'ai_bram', 'kind': 'aversion', 'subject': 'fire',
                    'effect': 'reinforce', 'salience': 'significant', 'weight': 1,
                }],
            },
        )
    assert next(row for row in character_evolution_projection(state, 'ai_bram')['durableAdaptations'] if row['kind'] == 'aversion')['status'] == 'consolidated'
    _round(state, 4)
    apply_canonical_consequence(
        state, family='clue', consequence_id='safe-fire', actor_id='ai_bram',
        data={'label': 'Controlled fire', 'developmentSignals': [{
            'actorId': 'ai_bram', 'kind': 'aversion', 'subject': 'fire', 'effect': 'challenge', 'salience': 'significant', 'weight': 1,
        }]},
    )
    assert next(row for row in character_evolution_projection(state, 'ai_bram')['durableAdaptations'] if row['kind'] == 'aversion')['status'] == 'challenged'
    _round(state, 5)
    apply_canonical_consequence(
        state, family='clue', consequence_id='fire-retired', actor_id='ai_bram',
        data={'label': 'Adaptation retired', 'developmentSignals': [{
            'actorId': 'ai_bram', 'kind': 'aversion', 'subject': 'fire', 'effect': 'retire', 'salience': 'major', 'weight': 1, 'durableHint': True,
        }]},
    )
    evo = character_evolution_projection(state, 'ai_bram')
    assert not any(row['kind'] == 'aversion' and row.get('subject') == 'fire' for row in evo['durableAdaptations'])
    retired = next(row for row in evo['retiredAdaptations'] if row['kind'] == 'aversion' and row.get('subject') == 'fire')
    assert retired['status'] == 'retired'
    assert retired['evidenceEventIds']


def test_v284_1_model_same_call_auto_commit_cannot_create_psychological_signal() -> None:
    state = _state()
    proposals = [{
        'family': 'location_state',
        'consequenceId': 'north-door',
        'summary': 'La porte nord est détruite.',
        'evidence': 'porte nord est détruite',
        'actorId': 'ai_bram',
        'targetActorIds': [],
        'visibility': 'shared',
        'visibleActorIds': [],
        'data': {
            'locationId': 'north-door',
            'condition': 'destroyed',
            'accessible': True,
            'developmentSignals': [{
                'actorId': 'ai_bram', 'kind': 'aversion', 'subject': 'doors',
                'salience': 'transformative', 'durableHint': True, 'weight': 3,
            }],
        },
    }]
    result = process_gm_consequence_proposals(
        state,
        proposals,
        public_text='La porte nord est détruite dans l’explosion.',
        auto_commit_grounded_shared=True,
    )
    assert result['committed']
    committed_event_id = result['committed'][0]['committedEventId']
    event = next(row for row in state['canonicalTimeline']['events'] if row['id'] == committed_event_id)
    assert event['details']['developmentSignals'] == []
    assert character_evolution_projection(state, 'ai_bram')['durableAdaptations'] == []


def test_v284_1_invalid_or_unknown_actor_signals_are_rejected() -> None:
    state = _state()
    rows = normalize_development_signals(state, [
        {'actorId': 'missing', 'kind': 'loyalty', 'subject': 'Alice'},
        {'actorId': 'ai_bram', 'kind': 'mind_reading', 'subject': 'Alice'},
        {'actorId': 'ai_bram', 'kind': 'loyalty', 'targetActorId': 'human_1', 'weight': 99, 'salience': 'nonsense'},
    ])
    assert len(rows) == 1
    assert rows[0]['weight'] == 3
    assert rows[0]['salience'] == 'routine'


def test_v284_1_disabled_policy_preserves_v283_only() -> None:
    state = _state()
    state['config']['characterEvolutionPolicy'] = {'mode': 'disabled'}
    _relationship(state, round_no=1, bram_trust=0, source='character_frame')
    _relationship(state, round_no=2, bram_trust=2)
    _relationship(state, round_no=3, bram_trust=3)
    evo = ensure_character_evolution_runtime(state)['actors']['ai_bram']
    assert evo['durableAdaptations'] == []
    assert evo['baselineGoalState']['status'] == 'active'


def test_v284_1_prompt_distinguishes_durable_adaptation_from_momentary_state() -> None:
    state = _state()
    _relationship(state, round_no=1, bram_trust=0, source='character_frame')
    _relationship(state, round_no=2, bram_trust=2)
    _relationship(state, round_no=3, bram_trust=3)
    frame = character_development_prompt_frame(state, 'ai_bram')
    assert 'Durable adaptations from repeated/major canonical experience' in frame
    assert 'loyalty toward Sable' in frame
    assert 'revisable' in frame
    assert len(frame) < 3200


def test_v284_1_evolution_projection_is_role_scoped_by_canonical_visibility() -> None:
    state = _state()
    _round(state, 2)
    apply_canonical_consequence(
        state,
        family='clue',
        consequence_id='sable-secret-oath',
        actor_id='ai_sable',
        visibility='actors',
        visible_actor_ids=['ai_sable'],
        data={
            'label': 'Secret oath',
            'developmentSignals': [{
                'actorId': 'ai_sable', 'kind': 'loyalty', 'targetActorId': 'human_1', 'subject': 'Alice',
                'salience': 'major', 'durableHint': True, 'weight': 1,
            }],
        },
    )
    sable = character_evolution_projection(state, 'ai_sable')
    bram = character_evolution_projection(state, 'ai_bram')
    assert any(row['kind'] == 'loyalty' and row['subject'] == 'Alice' for row in sable['durableAdaptations'])
    assert not any(row.get('subject') == 'Alice' for row in bram['durableAdaptations'])


def test_v284_1_player_view_exposes_only_own_evolution_projection() -> None:
    created = engine.create_game_session({
        'campaignName': 'v284-1 privacy',
        'humanPlayers': 1,
        'aiPlayers': 1,
        'aiCharacterRoster': [{
            'id': 'ai_sable', 'name': 'Sable', 'role': 'scout',
            'privateObjective': 'Protect the hidden route.',
            'secret': 'SABLE_EVOLUTION_SECRET',
        }],
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': 'economy'},
    })
    session_id = created['sessionId']
    human = created['state']['actors']['humans'][0]
    sable = created['state']['actors']['aiPlayers'][0]
    engine.commit_session_canonical_consequence(session_id, {
        'family': 'clue',
        'consequenceId': 'sable-private-change',
        'summary': 'Sable makes a private durable commitment.',
        'actorId': sable['id'],
        'visibility': 'actors',
        'visibleActorIds': [sable['id']],
        'data': {
            'label': 'Private adaptation source',
            'developmentSignals': [{
                'actorId': sable['id'], 'kind': 'loyalty', 'subject': 'the hidden route',
                'salience': 'major', 'durableHint': True, 'weight': 1,
            }],
        },
    })
    human_view = engine.get_game_view(session_id, actor_id=human['id'])
    serialized = str(human_view)
    assert 'characterEvolutionRuntime' not in serialized
    assert 'the hidden route' not in serialized
    assert human_view['view']['characterEvolution']['actorId'] == human['id']
