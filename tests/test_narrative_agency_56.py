"""Narrative agency: durable commitments, actor-local knowledge and free speech."""
from copy import deepcopy
from types import SimpleNamespace

from branch_demo import table_round
from branch_demo.role_context import (
    _campaign_commitment_rows, _select_actor_memories, format_role_context_for_prompt,
)
from branch_demo.inhabited_region import record_population_interaction


def test_commitment_survives_later_exchanges_and_respects_recipients():
    state = {
        'seed': 56, 'config': {'campaignMode': 'campaign', 'campaignName': 'PR56'},
        'actors': {'humans': [], 'npcs': [], 'aiPlayers': []},
    }
    for i in range(20):
        record_population_interaction(
            state, character_id='npc1', kind='promise',
            text='unique anchoring promise' if i == 0 else f'other promise {i}',
            toward_actor_id='p1', recipients=['p1'], act_key=f'cmd{i}',
        )
    records = state['campaignContinuity']['populationContinuity']['byCharacterId']['npc1']['promises']
    assert len(records) == 20
    before = deepcopy(state)
    for kwargs in ({'gm': True}, {'actor_id': 'p1'}, {'actor_id': 'npc1'}):
        selected = _campaign_commitment_rows(state, 'unique anchoring', **kwargs)
        assert selected[0]['record']['actKey'] == 'cmd0'
        assert selected[0]['record']['executed'] is False
    assert _campaign_commitment_rows(state, 'unique anchoring', actor_id='p2') == []
    assert state == before
    prompt = format_role_context_for_prompt({
        'role': 'gm_presenter', 'campaignCommitments': _campaign_commitment_rows(state, 'unique anchoring', gm=True)
    })
    assert 'unique anchoring promise' in prompt
    assert 'not proof of execution' in prompt


def test_society_beliefs_are_actor_scoped(monkeypatch):
    state = {'campaignContinuity': {'populationOverlays': {'causalSocieties': {
        'knowledgeByActor': {
            'a': [{'eventId': 'evt-a', 'summary': 'distinct witness knowledge', 'currency': 'direct'}],
            'b': [{'eventId': 'evt-b', 'summary': 'private other knowledge', 'currency': 'rumour'}],
        }
    }}}}
    packet = _select_actor_memories(state, actor={'id': 'a'}, query='witness', role='npc_director')
    beliefs = [r for r in packet['selected'] if r['plane'] == 'society_belief']
    assert len(beliefs) == 1
    assert 'distinct witness knowledge' in beliefs[0]['text']
    assert 'private other knowledge' not in beliefs[0]['text']


def test_hearers_resolve_legacy_location_name_without_remote_listener(monkeypatch):
    actors = [{'id': 'p1', 'currentLocationId': 'loc-a'},
              {'id': 'npc1', 'currentLocation': 'Atelier'},
              {'id': 'p2', 'currentLocationId': 'loc-b'}]
    state = {'actors': {'humans': [actors[0], actors[2]], 'npcs': [actors[1]]},
             'scene': {'location': 'Atelier', 'locationId': 'loc-a'},
             'worldPrep': {'acceptedWorld': {'places': [
                 {'id': 'loc-a', 'name': 'Atelier'}, {'id': 'loc-b', 'name': 'Jardin'}
             ]}}}
    monkeypatch.setattr(table_round, 'api', lambda: SimpleNamespace(
        _get_actor_by_id=lambda _s, aid: next((a for a in actors if a['id'] == aid), None)
    ))
    assert set(table_round.hearers(state, 'p1')) == {'p1', 'npc1'}
    assert table_round.hearers(state, 'p2') == ['p2']
    assert table_round.hearers(state, 'unknown') == []


def test_hearers_bridge_legacy_slug_to_accepted_place_without_overriding_real_id(monkeypatch):
    actors = [{'id':'p1','currentLocationId':'loc-a','currentLocation':'Atelier'},
              {'id':'npc1','currentLocationId':'atelier','currentLocation':'Atelier'},
              {'id':'npc2','currentLocationId':'loc-b','currentLocation':'Atelier'},
              {'id':'npc3','currentLocationId':'jardin','currentLocation':'Jardin'}]
    state={'actors':{'humans':actors[:1],'npcs':actors[1:]},
           'scene':{'location':'Atelier','locationId':'atelier'},
           'worldPrep':{'acceptedWorld':{'places':[
               {'id':'loc-a','name':'Atelier'}, {'id':'loc-b','name':'Jardin'}]}}}
    monkeypatch.setattr(table_round,'api',lambda:SimpleNamespace(
        _get_actor_by_id=lambda _s,aid:next((a for a in actors if a['id']==aid),None)))
    before=deepcopy(state)
    assert set(table_round.hearers(state,'p1'))=={'p1','npc1'}
    assert set(table_round.hearers(state,'npc3'))=={'npc2','npc3'}
    assert state==before
