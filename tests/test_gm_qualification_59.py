"""Offline GM request qualification; no provider credentials or transport.

These checks attest request assembly and confidentiality, not LLM creativity.
"""
from copy import deepcopy
from branch_demo.role_context import build_role_context, format_role_context_for_prompt
from branch_demo.inhabited_region import record_population_interaction


def _state():
    alice={'id':'p1','name':'Alice','type':'human'}
    bob={'id':'p2','name':'Bob','type':'human'}
    npc={'id':'n1','name':'Mira','type':'npc'}
    state={'seed':59,'config':{'language':'fr','campaignMode':'campaign','campaignName':'59'},
           'actors':{'humans':[alice,bob],'npcs':[npc],'aiPlayers':[]},
           'scene':{'location':'Archive','status':'active','flowMode':'free'}}
    record_population_interaction(state,character_id='n1',kind='promise',
        text='Deux journées promises, une seule accomplie; aucune autre obligation.',
        commitment='Deux journées promises, une seule accomplie; aucune autre obligation.',
        toward_actor_id='p1',recipients=['p1'],act_key='alice-agreement')
    for i in range(10):
        record_population_interaction(state,character_id='n1',kind='promise',
            text=f'PRIVATE_BOB_59_{i}',toward_actor_id='p2',recipients=['p2'],act_key=f'bob-{i}')
    return state,alice,bob,npc


def test_generic_recall_is_not_crowded_out_by_other_seat():
    state,alice,bob,npc=_state()
    packet=build_role_context(state,role='gm_presenter',actor=alice,query='Rappelle-moi notre accord.')
    prompt=format_role_context_for_prompt(packet)
    assert 'Deux journées promises' in prompt
    assert 'une seule accomplie' in prompt
    assert 'PRIVATE_BOB_59' not in prompt
    assert 'Do not invent completion' in prompt
    assert packet['commitmentAudience']=='speaker_scoped'
    assert packet['campaignCommitments'][0]['record']['executed'] is False
    other=format_role_context_for_prompt(build_role_context(state,role='gm_presenter',actor=bob,query='Notre accord ?'))
    assert 'PRIVATE_BOB_59' in other
    assert 'Deux journées promises' not in other


def test_character_and_gm_planning_keep_authorized_commitments():
    state,alice,bob,npc=_state()
    gm=build_role_context(state,role='gm_presenter',query='Deux journées')
    assert gm['commitmentAudience']=='gm_only'
    assert any(x['record']['actKey']=='alice-agreement' for x in gm['campaignCommitments'])
    own=build_role_context(state,role='npc_director',actor=npc,query='Deux journées')
    assert any(x['record']['actKey']=='alice-agreement' for x in own['campaignCommitments'])
