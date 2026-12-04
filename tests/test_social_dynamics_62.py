"""Directional social perception, durable observations and local rumor boundaries."""
import json
from branch_demo import npc_runtime as npc
from branch_demo.canonical_consequences import apply_canonical_consequence, sync_social_relationship
from branch_demo.character_development import relationship_perspective
from branch_demo.role_context import build_role_context, format_role_context_for_prompt


def _state():
    def actor(aid, loc='archive', **extra):
        return {'id': aid, 'name': aid, 'type': 'npc', 'currentLocationId': loc, **extra}
    target=actor('target')
    local=actor('local')
    remote=actor('remote','port')
    dead=actor('dead',conditions=['dead'])
    state={'seed':62,'config':{'campaignName':'62','language':'fr'},
           'scene':{'locationId':'archive','location':'Archive'},
           'actors':{'humans':[{'id':'p1','name':'Alice','type':'human'},
                              {'id':'p2','name':'Bob','type':'human'}],
                     'npcs':[target,local,remote,dead],'aiPlayers':[]}}
    return state,target,local,remote,dead


def _observations(state):
    return state['campaignContinuity']['populationOverlays']['socialObservationsByActor']


def test_directional_neutral_trust_is_not_other_persons_trust():
    state,*_= _state()
    apply_canonical_consequence(state,family='relationship',consequence_id='p1-target',
        data={'actorIds':['p1','target'],'trust':4,'perspectives':{
            'p1':{'trust':4,'stance':'trusted'},'target':{'trust':0,'stance':'working'}}})
    sync_social_relationship(state,actor_id='p1',target_actor_id='target',
        social_resolution={'narrativeTranslation':{'responseShape':'concession'}})
    assert relationship_perspective(state,'target','p1')['trust']==1
    assert relationship_perspective(state,'p1','target')['trust']==4


def test_observations_persist_and_scope_to_holder_and_interlocutor():
    state,target,local,*_ = _state()
    for _ in range(2):
        npc._remember_personal_exchange(state,npc_id='target',counterpart_id='p1',
            signal='friendly',summary='ALICE_HELP_62',place_id='archive')
    npc._remember_personal_exchange(state,npc_id='target',counterpart_id='p2',
        signal='hostile',summary='BOB_THREAT_62',place_id='archive')
    npc._remember_personal_exchange(state,npc_id='local',counterpart_id='p1',
        signal='neutral',summary='LOCAL_PRIVATE_62',place_id='archive')
    for i in range(6):
        npc._remember_personal_exchange(state,npc_id='target',counterpart_id=f'other-{i}',
            signal='neutral',summary=f'Other {i}',place_id='archive')
    state=json.loads(json.dumps(state))
    observations=_observations(state)['target']
    assert observations['p1']['directDisposition']=='trusting'
    assert observations['p2']['directDisposition']=='hostile'
    assert observations['p1']['places']['archive']['friendly']==2
    packet=build_role_context(state,role='npc_director',actor=target,query='Bonjour',
                             counterpart_actor_id='p1')
    assert packet['socialObservations'][0]['actorId']=='p1'
    prompt=format_role_context_for_prompt(packet)
    assert 'ALICE_HELP_62' in prompt
    assert 'LOCAL_PRIVATE_62' not in prompt
    other=build_role_context(state,role='npc_director',actor=local,query='Bonjour')
    assert 'ALICE_HELP_62' not in format_role_context_for_prompt(other)


def test_propagation_rejects_remote_dead_and_private_exchange(monkeypatch):
    state,target,local,remote,dead=_state()
    target['npcFrame']={'relationWeb':{'linkedNpcIds':['local','remote','dead'],'visibility':'public'},
                        'locationAnchors':['Archive'],'rumorProfile':{'active':True,'defaultScope':'local'}}
    for a in (local,remote,dead):
        a['npcFrame']={'locationAnchors':['Archive']}
    # Keep the declared relation graph stable to test propagation itself.
    monkeypatch.setattr(npc,'ensure_npc_runtime_state',lambda s:s)
    args={'npc_id':'target','source_actor_id':'p1','source_actor_name':'Alice','signal':'hostile'}
    assert npc.build_npc_relation_propagation_frame(state,text='En privé, SECRET_62',**args) is None
    assert npc.build_npc_rumor_frame(state,text='SECRET_62 publiquement',reason='utterance:private_exchange',**args) is None
    frame=npc.build_npc_relation_propagation_frame(state,text='Je parle publiquement.',**args)
    assert frame['affectedNpcIds']==['local']
    rows=_observations(state)
    assert set(rows)=={'local'}
    assert rows['local']['p1']['indirectCount']==1
    assert rows['local']['p1']['directDisposition']=='unknown'
    state['lastNpcRelationPropagationFrame']=frame
    local['currentLocationId']='port'
    assert npc.build_npc_rumor_frame(state,text='Je parle publiquement.',**args) is None
