"""Opening-position and local-effect contracts; no live data or provider."""
import os
import tempfile
from copy import deepcopy
from pathlib import Path

import pytest

R = Path(tempfile.mkdtemp(prefix='talevyr-faithful-presence-tests-'))
os.environ.update(DB_PATH=str(R/'game.sqlite'), TALEVYR_BETA_ROOT=str(R/'control'),
                  TALEVYR_BETA_SPACES=str(R/'spaces'), TALEVYR_BETA_TRANSPORT_ROOT=str(R/'transport'),
                  TALEVYR_REGIE_DB=str(R/'regie.sqlite'), TALEVYR_CREDENTIALS_FILE=str(R/'none.json'),
                  TALEVYR_SERVER_PROFILE='rpg', TALEVYR_INFERENCE_PAUSED='1')
from branch_demo import opening_presence as presence
from branch_demo.temporal_memory import actor_known_fact

assert Path(presence.__file__).resolve().is_relative_to(Path(__file__).resolve().parents[1])


def state(fresh=True):
    return {'meta': {'openingPresenceProtocol': presence.PROTOCOL} if fresh else {},
            'turn': 0, 'lobby': {'phase': 'preparation'},
            'scene': {'location': 'Atelier du canal', 'status': 'staged'},
            'actors': {'humans': [{'id': 'alice', 'name': 'Alice'}, {'id': 'bob', 'name': 'Bob'}],
                       'aiPlayers': [], 'npcs': [{'id': 'guide', 'name': 'Guide', 'currentLocation': 'Atelier du canal'}]},
            'campaignFrame': {'sceneLocationId': 'canal', 'locations': [
                {'id': 'canal', 'name': 'Atelier du canal', 'aliases': ['Le petit atelier']},
                {'id': 'quay', 'name': 'Quai réservé', 'aliases': []}]}}


def proposal():
    return {'initialPositions': [
        {'actorId': 'alice', 'locationRef': {'id': 'canal', 'label': 'Atelier du canal'}},
        {'actorId': 'bob', 'locationRef': {'id': 'quay', 'label': 'Quai réservé'}}]}


def test_legacy_missing_positions_are_unknown_not_reconstructed_from_scene():
    s = state(False); before = deepcopy(s)
    rows = presence.validate_initial_positions(s, {'text': 'Vous êtes tous ici.'})
    assert rows == []
    assert presence.apply_initial_positions(s, rows) == {'appliedActorIds': [], 'eventIds': []}
    assert presence.actor_place_ref(s, 'alice') is None and s == before


def test_new_protocol_requires_explicit_complete_player_presence():
    s = state(); before = deepcopy(s)
    with pytest.raises(ValueError, match='manquantes'):
        presence.validate_initial_positions(s, {'raw': {'text': 'Alice est dans la scène.'}})
    with pytest.raises(ValueError, match='incomplètes'):
        presence.validate_initial_positions(s, {'initialPositions': proposal()['initialPositions'][:1]})
    assert s == before


@pytest.mark.parametrize('mutate', [
    lambda p: p.update(initialPositions=None),
    lambda p: p['initialPositions'].append(deepcopy(p['initialPositions'][0])),
    lambda p: p['initialPositions'][0].update(actorId='outside-campaign'),
    lambda p: p['initialPositions'][0].update(command='move-anyone'),
    lambda p: p['initialPositions'][0]['locationRef'].update(id='unknown-location'),
    lambda p: p['initialPositions'][0]['locationRef'].update(label='Unapproved alias'),
    lambda p: p['initialPositions'][0]['locationRef'].update(privateAudience=['bob']),
    lambda p: p['initialPositions'][0].update(locationRef={'id': ['canal']}),
])
def test_invalid_batch_rejected_before_any_position_or_event_changes(mutate):
    s = state(); before = deepcopy(s); p = proposal(); mutate(p)
    with pytest.raises(ValueError):
        presence.validate_initial_positions(s, p)
    assert s == before


def test_separated_players_keep_distinct_positions_with_private_versioned_provenance():
    s = state(); rows = presence.validate_initial_positions(s, {'raw': proposal()})
    result = presence.apply_initial_positions(s, rows)
    assert result['appliedActorIds'] == ['alice', 'bob'] and len(result['eventIds']) == 2
    assert presence.actor_place_ref(s, 'alice') == {'id': 'canal', 'label': 'Atelier du canal'}
    assert presence.actor_place_ref(s, 'bob') == {'id': 'quay', 'label': 'Quai réservé'}
    assert s['scene']['location'] == 'Atelier du canal' and s['turn'] == 0
    assert actor_known_fact(s, 'actor.alice.location', 'alice')['value'] == 'Atelier du canal'
    assert actor_known_fact(s, 'actor.bob.location', 'bob')['value'] == 'Quai réservé'
    assert actor_known_fact(s, 'actor.bob.location', 'alice') is None
    assert actor_known_fact(s, 'actor.alice.location', 'bob') is None
    assert all(e['kind'] == 'opening_presence_established' and e['visibility'] == 'actors'
               and e['source'] == presence.SOURCE for e in s['canonicalTimeline']['events'])
    before = deepcopy(s)
    assert presence.apply_initial_positions(s, rows) == {'appliedActorIds': [], 'eventIds': []}
    assert s == before


def test_accepted_alias_identifies_same_place_but_cannot_relocate_authored_character():
    s = state(); s['actors']['humans'][0]['currentLocation'] = 'Le petit atelier'
    p = proposal(); p['initialPositions'][0]['locationRef']['label'] = 'Le petit atelier'
    rows = presence.validate_initial_positions(s, p)
    assert rows[0]['locationRef'] == {'id': 'canal', 'label': 'Atelier du canal'}
    p['initialPositions'][0]['locationRef'] = {'id': 'quay', 'label': 'Quai réservé'}
    before = deepcopy(s)
    with pytest.raises(ValueError, match='contradictoire'):
        presence.validate_initial_positions(s, p)
    assert s == before


def test_existing_npc_position_optional_and_not_silently_reassigned():
    s = state(); rows = presence.validate_initial_positions(s, proposal())
    assert len(rows) == 2
    p = proposal(); p['initialPositions'].append({'actorId': 'guide', 'locationRef': {'id': 'quay', 'label': 'Quai réservé'}})
    with pytest.raises(ValueError, match='contradictoire'):
        presence.validate_initial_positions(s, p)


def test_ai_player_also_requires_position_but_npc_does_not():
    s = state(); s['actors']['aiPlayers'].append({'id': 'companion', 'name': 'Compagnon'})
    with pytest.raises(ValueError, match='incomplètes'):
        presence.validate_initial_positions(s, proposal())
    p = proposal(); p['initialPositions'].append({'actorId': 'companion', 'locationRef': {'id': 'canal'}})
    assert len(presence.validate_initial_positions(s, p)) == 3


def test_opening_cannot_change_positions_after_play_or_after_validation_race():
    s = state(); rows = presence.validate_initial_positions(s, proposal())
    s['actors']['humans'][1]['currentLocation'] = 'Atelier du canal'; before = deepcopy(s)
    with pytest.raises(ValueError, match='contradictoire'):
        presence.apply_initial_positions(s, rows)
    assert s == before
    for phase, turn in [('in_play', 0), ('preparation', 1)]:
        s = state(); s['lobby']['phase'] = phase; s['turn'] = turn; before = deepcopy(s)
        with pytest.raises(ValueError, match='après le début'):
            presence.apply_initial_positions(s, rows)
        assert s == before


def test_local_effect_reads_current_actor_position_without_scene_fallback_or_mutation():
    s = state(); before = deepcopy(s)
    assert presence.local_effect_allowed(s, 'alice', 'canal') == (False, 'material_actor_position_unknown')
    assert s == before
    presence.apply_initial_positions(s, presence.validate_initial_positions(s, proposal()))
    before = deepcopy(s)
    assert presence.local_effect_allowed(s, 'alice', 'canal') == (True, '')
    assert presence.local_effect_allowed(s, 'alice', 'Le petit atelier') == (True, '')
    assert presence.local_effect_allowed(s, 'bob', 'canal') == (False, 'material_actor_not_at_location')
    assert presence.local_effect_allowed(s, 'alice', 'unknown-place') == (False, 'material_target_location_unestablished')
    assert s == before


def test_existing_movement_can_identify_new_place_without_rewriting_others():
    s = state(False); s['actors']['humans'][0]['currentLocation'] = 'Nouveau débarcadère'
    assert presence.actor_place_ref(s, 'alice') == {'id': 'nouveau_d_barcad_re', 'label': 'Nouveau débarcadère'}
    assert presence.local_effect_allowed(s, 'alice', 'Nouveau débarcadère') == (True, '')
    assert presence.actor_place_ref(s, 'bob') is None


def test_ambiguous_alias_or_mismatched_id_label_does_not_establish_locality():
    s = state(False)
    s['campaignFrame']['locations'][0]['aliases'].append('Le lieu')
    s['campaignFrame']['locations'][1]['aliases'].append('Le lieu')
    s['actors']['humans'][0]['currentLocation'] = 'Le lieu'
    before = deepcopy(s)
    assert presence.actor_place_ref(s, 'alice') is None
    assert presence.local_effect_allowed(s, 'alice', 'canal') == (False, 'material_actor_position_unknown')
    assert s == before
    s['actors']['humans'][0]['currentLocation'] = 'Atelier du canal'
    assert presence.local_effect_allowed(s, 'alice', {'id': 'canal', 'label': 'Quai réservé'}) == (False, 'material_target_location_unestablished')
