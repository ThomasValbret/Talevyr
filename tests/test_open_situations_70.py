from copy import deepcopy
import json
import pytest
from branch_demo.open_situations import add_request, validate, live_context, local_successor, apply_dossier
from branch_demo.causal_narrative import bind_thread_proposals

def _request():
    state={'config':{'launchIntent':{'gameTypes':['romance','investigation']}}}
    t={'id':'hook','facts':[{'id':'fact'}],'placeIds':['a']}
    req=add_request(state,{'world':{'places':[{'id':'a'}]},'causalThreads':[t],
                           'requiredJsonShape':{},'hardConstraints':[]})
    handles=[]
    for activity, channels in [('romance',['conversation','shared_activity']),('investigation',['document','testimony'])]:
        for channel in channels:
            handles.append({'id':channel,'activity':activity,'channel':channel,'threadId':'hook',
                            'factIds':['fact'],'placeId':'a','offer':channel+' opportunity','possibleChange':'Possible change '+channel})
    plan={'raw':{'causalThreadIds':['hook'],'openSituation':{'premise':'A shared local task','handles':handles,'ifIgnored':'Work continues'}}}
    bind_thread_proposals(plan,[t])
    return req,plan

def test_mixed_activity_non_linear_and_no_mandatory_mystery():
    req,plan=_request()
    before=deepcopy(plan)
    result=validate(plan,req)
    assert plan==before
    assert result['status']=='structured_proposal'
    assert all(h['optional'] and not h['outcomesCommitted'] for h in result['handles'])
    doc={'scenarioId':'s','causalSituation':{},'playablePlaces':[{'placeId':'a'},{'placeId':'b'}],
         'concretePuzzle':{},'antagonistCharacterId':'x','mysteryFacts':['secret']}
    apply_dossier(doc,result)
    assert len(doc['openApproaches'])==4 and 'concretePuzzle' not in doc and 'antagonistCharacterId' not in doc
    assert len(doc['playablePlaces'][0]['opportunities'])==4
    assert len(doc['playablePlaces'][1]['opportunities'])==1
    assert json.loads(json.dumps(doc))==doc

@pytest.mark.parametrize('mutation', ['fact','place','channel','duplicate','bottleneck','required'])
def test_invalid_proposals_fail_closed(mutation):
    req,plan=_request()
    handles=plan['raw']['openSituation']['handles']
    if mutation=='fact': handles[0]['factIds']=['invented']
    if mutation=='place': handles[0]['placeId']='unknown'
    if mutation=='channel': handles[0]['channel']='combat'
    if mutation=='duplicate': handles[0]['offer']=handles[1]['offer']
    if mutation=='bottleneck': handles.pop(0)
    if mutation=='required': handles[0]['required']=True
    with pytest.raises(ValueError): validate(plan,req)

def test_legacy_is_not_qualified_and_local_successor_does_not_invent_effects(monkeypatch):
    req,plan=_request()
    assert validate({},req)['status']=='legacy_unqualified'
    from branch_demo import causal_narrative
    monkeypatch.setattr(causal_narrative,'causal_thread_context',lambda *a,**kw: [
        {'id':'current','anchorFactId':'new-fact','anchorPlaceIds':['a'],'facts':[{'id':'new-fact'}]}])
    state={'config':{'launchIntent':{'gameTypes':['romance']}},'scene':{'locationId':'a'}}
    before=deepcopy(state)
    new=local_successor(state,{'places':[{'id':'a'}]})
    assert state==before
    assert new['status']=='local_current_world'
    assert all(h['factIds']==['new-fact'] for h in new['handles'])
    assert not new['outcomesCommitted']
