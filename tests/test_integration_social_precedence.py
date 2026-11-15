"""Branches touched by E that require explicit review coverage.

Run in a fresh process with DB_PATH and credentials pointing to disposable data.
"""
from pathlib import Path
import pytest
from branch_demo import engine
from branch_demo.canonical_consequences import apply_canonical_consequence


@pytest.mark.parametrize('trust,stance,actor_attitude,expected', [
    (2, 'guarded', 'neutral', 'favorable'),
    (2, 'strained', 'neutral', 'favorable'),
    (2, 'hostile', 'neutral', 'hostile'),
    (-2, 'warm', 'neutral', 'wary'),
    (2, 'guarded', 'hostile', 'hostile'),
])
def test_canonical_trust_preserves_hostility_and_negative_trust(trust, stance, actor_attitude, expected):
    assert Path(engine.__file__).resolve().is_relative_to(Path(__file__).resolve().parents[1])
    actor = {'id': 'actor', 'name': 'Intervenant', 'type': 'human'}
    target = {'id': 'target', 'name': 'Interlocuteur', 'type': 'npc',
              'socialPosture': {'attitude': actor_attitude, 'pressureState': 'calm',
                                'dominantLever': 'duty', 'commitmentStrength': 'medium', 'stakesLevel': 'low'}}
    state = {'actors': {'humans': [actor], 'npcs': [target], 'aiPlayers': []},
             'config': {'language': 'fr'}, 'content': {'ruleset': {'id': 'graphwrite_edge'}},
             'scene': {'id': 'scene'}}
    apply_canonical_consequence(state, family='relationship', consequence_id='actor-target',
        actor_id='target', target_actor_ids=['actor'], visibility='shared',
        data={'actorIds': ['actor', 'target'], 'trust': trust, 'stance': stance,
              'perspectives': {'target': {'trust': trust, 'stance': stance}}})
    frame = engine._build_social_resolution_frame(state, actor=actor, target_actor=target,
        text='Je négocie un passage.', social_attempt={'kind': 'social_attempt', 'subtype': 'negotiation'})
    assert frame['targetSocialPosture']['attitude'] == expected
    assert frame['targetSocialPosture']['canonicalRelationship']['trust'] == trust
