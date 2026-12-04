"""Public portal authority and financed-mode counterexamples."""
import json
import httpx
import pytest
from fastapi import HTTPException
from test_beta_13_1 import world, base
from test_beta_accounts import env
from branch_demo import regie


def test_deep_preparation_phases_are_explicit():
    for role in ('world_foundry', 'creative_critique'):
        assert role in regie.PHASES
        assert regie.policy(role)['method'] == 'staged_provider_v1'
    assert regie.policy('companion_director')['method'] == 'on_demand_v1'


def test_narrative_grant_not_organization(world):
    c,s,h,users,spaces,parties,api,rpc=world
    sp=spaces['a']; party=parties['a']; pb=base(sp,party)
    uid,p,ph=users['member131']
    endpoint=pb+'/engine/api/play/sessions/native-a/gm-assist'
    assert c.get(endpoint).status_code==403
    assert c.put('/api/beta/spaces/'+sp+'/members',
                 json={'user':uid,'role':'player','active':True},headers=h).status_code==200
    assert p.get(endpoint).status_code==403
    assert c.put('/api/beta/admin/parties/'+party+'/gm',
                 json={'user':uid,'active':True},headers=h).status_code==200
    assert p.get(endpoint).status_code==200
    assert p.post(pb+'/invitations',json={},headers=ph).status_code==403
    assert c.put('/api/beta/admin/parties/'+party+'/gm',
                 json={'user':uid,'active':False},headers=h).status_code==200
    assert p.get(endpoint).status_code==403


def test_financed_rich_requires_foundry_and_critique(world,monkeypatch):
    c,s,h,users,spaces,parties,api,rpc=world
    sp=spaces['a']; party=parties['a']
    with s.db() as db:
        owner=dict(db.execute('SELECT * FROM users WHERE super=1').fetchone())
        db.execute('INSERT INTO party_setup VALUES (?,?)',(party,json.dumps({'gmMode':'ai_gm'})))
        row=dict(db.execute('SELECT * FROM parties WHERE id=?',(party,)).fetchone())
    monkeypatch.setattr(api.finance,'policies',lambda _: {r:{'model':'gpt-6-luna'} for r in ('scenario_plan','npc_and_cast','opening_frame','gm_presenter')})
    with pytest.raises(HTTPException) as ex:api.configure_financed(row,owner,'audit-test')
    assert ex.value.status_code==409
    assert 'world_foundry' in ex.value.detail and 'creative_critique' in ex.value.detail


def test_human_gm_companions_do_not_require_paid_world_preparation(world,monkeypatch):
    c,s,h,users,spaces,parties,api,rpc=world
    setup={'name':'Human GM','humanPlayers':1,'gmMode':'human_gm','aiPlayers':1}
    cfg=api._bootstrap_from_setup(setup,'join')
    assert cfg['generationCostPolicy']['preGame']['providerTasks']==[]
    party=parties['a']
    with s.db() as db:
        owner=dict(db.execute('SELECT * FROM users WHERE super=1').fetchone())
        db.execute('INSERT INTO party_setup VALUES (?,?)',(party,json.dumps(setup)))
        row=dict(db.execute('SELECT * FROM parties WHERE id=?',(party,)).fetchone())
    policies={'companion_director':{'model':'gpt-6-luna'}}
    monkeypatch.setattr(api.finance,'policies',lambda _:policies)
    calls=[]
    def capture(space,path,method='GET',body=None,**kwargs):
        calls.append((path,body))
        return httpx.Response(200,json={'configured':True})
    monkeypatch.setattr(api,'backend',capture)
    api.configure_financed(row,owner,'audit-test')
    assert calls[0][1]['policy']==policies
