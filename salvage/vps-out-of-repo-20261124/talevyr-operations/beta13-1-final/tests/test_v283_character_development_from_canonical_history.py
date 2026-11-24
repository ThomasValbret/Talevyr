from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_DB = Path('/tmp/graphwrite_rpg_v283_character_development.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)

import branch_demo.engine as engine
from branch_demo.canonical_consequences import apply_canonical_consequence, ensure_consequence_ledger, sync_social_relationship
from branch_demo.character_development import (
    character_development_projection,
    character_development_prompt_frame,
    ensure_character_development_runtime,
    relationship_perspective,
    seed_relationship_baselines,
)
from branch_demo.temporal_memory import seed_initial_timeline
from db.database import init_db


@pytest.fixture(autouse=True)
def clean_db() -> None:
    TEST_DB.unlink(missing_ok=True)
    init_db()
    yield


def _minimal_state() -> dict:
    state = {
        'sessionId': 'v283-unit',
        'turn': 0,
        'scene': {'id': 'scene_1', 'location': 'Archive', 'objective': 'Reach the vault', 'danger': 'Closing shutters', 'round': 1, 'status': 'active', 'progress': 0, 'threat': 0, 'clockTarget': 8},
        'actors': {
            'humans': [{'id': 'human_1', 'name': 'Alice', 'type': 'human', 'stats': {'presence': 1, 'wits': 1, 'grit': 1}, 'harm': 0, 'maxHarm': 4, 'conditions': []}],
            'aiPlayers': [
                {'id': 'ai_bram', 'name': 'Bram', 'type': 'ai', 'role': 'guardian', 'privateObjective': 'Reach the archive without losing the group.', 'stats': {'presence': 1, 'wits': 1, 'grit': 2}, 'harm': 0, 'maxHarm': 4, 'conditions': []},
                {'id': 'ai_sable', 'name': 'Sable', 'type': 'ai', 'role': 'scout', 'privateObjective': 'Reach the archive before Bram.', 'stats': {'presence': 1, 'wits': 2, 'grit': 1}, 'harm': 0, 'maxHarm': 4, 'conditions': []},
            ],
            'npcs': [{'id': 'npc_guard', 'name': 'Guard', 'type': 'npc', 'stats': {'presence': 0, 'wits': 1, 'grit': 1}, 'harm': 0, 'maxHarm': 3, 'conditions': []}],
        },
        'characterControl': {
            'relationshipMap': [
                {'fromActorId': 'ai_bram', 'toActorId': 'ai_sable', 'relation': 'old comrades', 'pressure': 'different risk tolerance', 'trust': 'high'},
                {'fromActorId': 'ai_sable', 'toActorId': 'ai_bram', 'relation': 'reliable but controlling', 'pressure': 'speed versus safety', 'trust': 'strained'},
            ],
            'relationshipArcs': [],
        },
    }
    seed_initial_timeline(state)
    ensure_consequence_ledger(state)
    return state


def test_v283_existing_relationship_map_is_reused_as_directional_canonical_baseline() -> None:
    state = _minimal_state()
    count = seed_relationship_baselines(state)
    assert count == 1
    bram_to_sable = relationship_perspective(state, 'ai_bram', 'ai_sable')
    sable_to_bram = relationship_perspective(state, 'ai_sable', 'ai_bram')
    assert bram_to_sable['trust'] == 2
    assert bram_to_sable['relation'] == 'old comrades'
    assert sable_to_bram['trust'] == -1
    assert sable_to_bram['relation'] == 'reliable but controlling'
    assert bram_to_sable['trust'] != sable_to_bram['trust']


def test_v283_social_resolution_changes_target_perspective_not_both_directions() -> None:
    state = _minimal_state()
    seed_relationship_baselines(state)
    before_bram = relationship_perspective(state, 'ai_bram', 'ai_sable')['trust']
    before_sable = relationship_perspective(state, 'ai_sable', 'ai_bram')['trust']
    sync_social_relationship(
        state,
        actor_id='ai_bram',
        target_actor_id='ai_sable',
        social_resolution={'outcome': 'success', 'narrativeTranslation': {'responseShape': 'concession', 'counterPressure': 'none'}},
    )
    after_bram = relationship_perspective(state, 'ai_bram', 'ai_sable')['trust']
    after_sable = relationship_perspective(state, 'ai_sable', 'ai_bram')['trust']
    assert after_bram == before_bram
    assert after_sable == before_sable + 1


def test_v283_fulfilled_and_broken_commitments_have_directional_relationship_consequences() -> None:
    state = _minimal_state()
    seed_relationship_baselines(state)
    base = relationship_perspective(state, 'human_1', 'ai_bram')
    assert base == {}
    apply_canonical_consequence(
        state,
        family='commitment',
        consequence_id='bram-protect-alice',
        actor_id='ai_bram',
        data={'promisorActorId': 'ai_bram', 'beneficiaryActorIds': ['human_1'], 'text': 'Protect Alice during the retreat.', 'status': 'active'},
    )
    apply_canonical_consequence(state, family='commitment', consequence_id='bram-protect-alice', actor_id='ai_bram', data={'status': 'fulfilled'})
    alice_view = relationship_perspective(state, 'human_1', 'ai_bram')
    bram_view = relationship_perspective(state, 'ai_bram', 'human_1')
    assert alice_view['trust'] == 1
    assert alice_view['lastCommitmentId'] == 'bram-protect-alice'
    assert bram_view['trust'] == 0

    apply_canonical_consequence(
        state,
        family='commitment',
        consequence_id='bram-return-key',
        actor_id='ai_bram',
        data={'promisorActorId': 'ai_bram', 'beneficiaryActorIds': ['human_1'], 'text': 'Return the black key.', 'status': 'active'},
    )
    apply_canonical_consequence(state, family='commitment', consequence_id='bram-return-key', actor_id='ai_bram', data={'status': 'broken'})
    alice_view = relationship_perspective(state, 'human_1', 'ai_bram')
    assert alice_view['trust'] == -1
    assert alice_view['stance'] == 'strained'


def test_v283_current_goals_are_derived_from_canon_without_overwriting_baseline_objective() -> None:
    state = _minimal_state()
    seed_relationship_baselines(state)
    apply_canonical_consequence(
        state,
        family='commitment',
        consequence_id='bram-protect-alice',
        actor_id='ai_bram',
        data={'promisorActorId': 'ai_bram', 'beneficiaryActorIds': ['human_1'], 'text': 'Protect Alice during the retreat.', 'status': 'active'},
    )
    apply_canonical_consequence(
        state,
        family='injury',
        consequence_id='bram-health',
        actor_id='ai_bram',
        data={'actorId': 'ai_bram', 'label': 'Cracked ribs', 'status': 'active', 'harm': 2, 'severity': 2},
    )
    runtime = ensure_character_development_runtime(state, seed_relationships=False)
    bram = runtime['actors']['ai_bram']
    assert bram['baselineObjective'] == 'Reach the archive without losing the group.'
    assert bram['dominantGoal']['goalKind'] == 'commitment'
    kinds = [row['goalKind'] for row in bram['currentGoals']]
    assert 'commitment' in kinds
    assert 'injury_pressure' in kinds
    assert 'baseline_goal' in kinds
    assert bram['posture']['risk'] == 'cautious'
    # The static identity field is not silently rewritten by development.
    assert state['actors']['aiPlayers'][0]['privateObjective'] == 'Reach the archive without losing the group.'


def test_v283_goal_stack_returns_toward_baseline_after_obligation_and_injury_resolve() -> None:
    state = _minimal_state()
    apply_canonical_consequence(
        state,
        family='commitment',
        consequence_id='bram-protect-alice',
        actor_id='ai_bram',
        data={'promisorActorId': 'ai_bram', 'beneficiaryActorIds': ['human_1'], 'text': 'Protect Alice during the retreat.', 'status': 'active'},
    )
    apply_canonical_consequence(
        state,
        family='injury',
        consequence_id='bram-health',
        actor_id='ai_bram',
        data={'actorId': 'ai_bram', 'label': 'Cracked ribs', 'status': 'active', 'harm': 2, 'severity': 2},
    )
    before = character_development_projection(state, 'ai_bram')
    assert before['dominantGoal']['goalKind'] == 'commitment'
    apply_canonical_consequence(state, family='commitment', consequence_id='bram-protect-alice', actor_id='ai_bram', data={'status': 'fulfilled'})
    apply_canonical_consequence(state, family='injury', consequence_id='bram-health', actor_id='ai_bram', data={'status': 'clear', 'harm': 0, 'severity': 0, 'wounds': []})
    after = character_development_projection(state, 'ai_bram')
    assert after['dominantGoal']['goalKind'] == 'baseline_goal'
    assert after['posture']['risk'] == 'steady'


def test_v283_known_private_clue_can_shift_one_actor_goal_stack_without_peer_contamination() -> None:
    state = _minimal_state()
    apply_canonical_consequence(
        state,
        family='clue',
        consequence_id='service-passage',
        actor_id='ai_sable',
        visibility='actors',
        visible_actor_ids=['ai_sable'],
        data={'label': 'The maintenance passage bypasses the sealed archive gate.', 'status': 'discovered', 'discoveredByActorIds': ['ai_sable']},
    )
    sable = character_development_projection(state, 'ai_sable')
    bram = character_development_projection(state, 'ai_bram')
    assert any(row['goalKind'] == 'known_clue' for row in sable['currentGoals'])
    assert not any('maintenance passage' in row['text'].lower() for row in bram['currentGoals'])


def test_v283_canonical_relationship_changes_social_posture_and_mechanical_modifier() -> None:
    state = _minimal_state()
    actor = state['actors']['humans'][0]
    target = state['actors']['npcs'][0]
    apply_canonical_consequence(
        state,
        family='relationship',
        consequence_id='human-1-npc-guard',
        data={
            'actorIds': ['human_1', 'npc_guard'],
            'perspectives': {
                'npc_guard': {'trust': -4, 'stance': 'hostile', 'conflict': 'Alice broke the truce'},
                'human_1': {'trust': 0, 'stance': 'working'},
            },
            'trust': -4,
            'stance': 'hostile',
            'conflict': 'Alice broke the truce',
        },
    )
    hostile = engine._build_social_resolution_frame(state, actor=actor, target_actor=target, text='Laisse-nous passer.', social_attempt={'kind': 'social_attempt'})
    assert hostile['targetSocialPosture']['canonicalRelationship']['trust'] == -4
    assert hostile['targetSocialPosture']['attitude'] == 'hostile'
    hostile_mod = hostile['postureAdjustment']['totalModifier']

    apply_canonical_consequence(
        state,
        family='relationship',
        consequence_id='human-1-npc-guard',
        data={
            'perspectives': {
                'npc_guard': {'trust': 4, 'stance': 'trusted', 'conflict': ''},
                'human_1': {'trust': 0, 'stance': 'working'},
            },
            'trust': 4,
            'stance': 'trusted',
            'conflict': '',
        },
    )
    trusted = engine._build_social_resolution_frame(state, actor=actor, target_actor=target, text='Laisse-nous passer.', social_attempt={'kind': 'social_attempt'})
    assert trusted['targetSocialPosture']['attitude'] == 'favorable'
    assert trusted['postureAdjustment']['totalModifier'] != hostile_mod


def _session(seed: int = 28301):
    return engine.create_game_session({
        'campaignName': f'v283 development {seed}',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'aiCharacterRoster': [
            {'id': 'ai_bram', 'name': 'Bram', 'role': 'guardian', 'privateObjective': 'Reach the archive without losing the group.', 'secret': 'BRAM_V283_SECRET'},
            {'id': 'ai_sable', 'name': 'Sable', 'role': 'scout', 'privateObjective': 'Reach the archive first.', 'secret': 'SABLE_V283_SECRET'},
        ],
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': seed,
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'customPromptBundle': {'sceneStats': {'clockTarget': 12}},
    })


def test_v283_ai_prompt_uses_development_projection_with_no_extra_model_call() -> None:
    created = _session()
    state = created['state']
    bram = state['actors']['aiPlayers'][0]
    apply_canonical_consequence(
        state,
        family='commitment',
        consequence_id='bram-protect-alice',
        actor_id=bram['id'],
        data={'promisorActorId': bram['id'], 'beneficiaryActorIds': [state['actors']['humans'][0]['id']], 'text': 'Protect Alice during the retreat.', 'status': 'active'},
    )
    calls: list[str] = []

    def fake(**kwargs):
        calls.append(str(kwargs.get('user_prompt') or ''))
        return {'text': 'Bram abandonne la course et couvre Alice pendant le repli.', 'provider': 'qa', 'model': 'qa'}

    with patch.object(engine, 'call_chat_provider', fake):
        text = engine._auto_text_for_actor(state, bram)
    assert 'Bram' in text
    assert len(calls) == 1
    prompt = calls[0]
    assert 'Current character development' in prompt
    assert 'Honor the active commitment: Protect Alice during the retreat.' in prompt
    assert 'Reach the archive without losing the group.' in prompt
    assert 'SABLE_V283_SECRET' not in prompt


def test_v283_player_view_exposes_only_own_character_development_projection() -> None:
    created = _session(seed=28302)
    sid = created['sessionId']
    state = created['state']
    human = state['actors']['humans'][0]
    bram, sable = state['actors']['aiPlayers']
    apply_canonical_consequence(
        state,
        family='clue',
        consequence_id='sable-private-route',
        actor_id=sable['id'],
        visibility='actors',
        visible_actor_ids=[sable['id']],
        data={'label': 'Sable knows the private maintenance route.', 'status': 'discovered', 'discoveredByActorIds': [sable['id']]},
    )
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    view = engine.get_game_view(sid, actor_id=human['id'])
    serialized = json.dumps(view, ensure_ascii=False)
    assert view['view']['characterDevelopment']['actorId'] == human['id']
    assert 'Sable knows the private maintenance route.' not in serialized
    assert 'characterDevelopmentRuntime' not in serialized
    assert 'BRAM_V283_SECRET' not in serialized
    assert 'SABLE_V283_SECRET' not in serialized


def test_v283_prompt_frame_is_bounded_and_derived_not_independent_canon() -> None:
    state = _minimal_state()
    for idx in range(12):
        apply_canonical_consequence(
            state,
            family='commitment',
            consequence_id=f'bram-duty-{idx}',
            actor_id='ai_bram',
            data={'promisorActorId': 'ai_bram', 'beneficiaryActorIds': ['human_1'], 'text': f'Duty number {idx}', 'status': 'active'},
        )
    runtime = ensure_character_development_runtime(state)
    frame = character_development_prompt_frame(state, 'ai_bram', max_priorities=4, max_relationships=2)
    assert runtime['truth'] == 'derived_projection_not_independent_canon'
    assert frame.count('priority ') == 4
    assert len(frame) < 1800


def test_v283_private_commitment_does_not_change_unaware_beneficiary_relationship() -> None:
    state = _minimal_state()
    apply_canonical_consequence(
        state,
        family='commitment',
        consequence_id='bram-private-vow',
        actor_id='ai_bram',
        visibility='actors',
        visible_actor_ids=['ai_bram'],
        data={
            'promisorActorId': 'ai_bram',
            'beneficiaryActorIds': ['human_1'],
            'text': 'Silently make sure Alice reaches the archive.',
            'status': 'active',
        },
    )
    apply_canonical_consequence(
        state,
        family='commitment',
        consequence_id='bram-private-vow',
        actor_id='ai_bram',
        visibility='actors',
        visible_actor_ids=['ai_bram'],
        data={'status': 'fulfilled'},
    )
    # Alice was never allowed to observe the commitment transition; v283 must
    # not manufacture a relationship change in her epistemic state.
    assert relationship_perspective(state, 'human_1', 'ai_bram') == {}
    alice = character_development_projection(state, 'human_1')
    assert not any('Silently make sure Alice reaches the archive.' in str(row.get('text') or '') for row in alice.get('currentGoals') or [])


def test_v283_existing_relationship_arc_seed_is_reused_as_derived_interpretive_frame() -> None:
    state = _minimal_state()
    state['actors']['aiPlayers'][1]['relationshipArcSeeds'] = [{
        'pair': ['ai_bram', 'ai_sable'],
        'baseline': 'working trust under speed versus safety pressure',
        'phases': [
            {'phase': 'initial_balance', 'question': 'Can Sable rely on Bram without feeling constrained?'},
            {'phase': 'stress_test', 'question': 'Does Bram now look controlling rather than protective?'},
            {'phase': 'reckoning', 'question': 'Can Sable recommit after the conflict?'},
        ],
    }]
    apply_canonical_consequence(
        state,
        family='relationship',
        consequence_id='ai-bram-ai-sable',
        data={
            'actorIds': ['ai_bram', 'ai_sable'],
            'perspectives': {
                'ai_bram': {'trust': 1, 'stance': 'warm', 'source': 'probe'},
                'ai_sable': {'trust': -3, 'stance': 'strained', 'conflict': 'Bram keeps slowing her down', 'source': 'probe'},
            },
            'trust': -3,
            'stance': 'strained',
            'conflict': 'Bram keeps slowing her down',
        },
    )
    sable = character_development_projection(state, 'ai_sable')
    relation = next(row for row in sable['relationships'] if row['targetActorId'] == 'ai_bram')
    assert relation['arc']['phase'] == 'stress_test'
    assert relation['arc']['question'] == 'Does Bram now look controlling rather than protective?'
    assert relation['arc']['derivedNotCanonical'] is True
    # The relationship arc is guidance derived from pre-existing authoring
    # material; the canonical relationship record remains the source of truth.
    assert relation['trust'] == -3
