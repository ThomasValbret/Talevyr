"""A rolled-back unconfirmed action retains diagnostics, never game effects."""
from copy import deepcopy
from test_talevyr_lot5_integration import game
from test_talevyr_lot7 import target_scene,command,persist
from branch_demo import engine,providers


def test_unconfirmed_action_retains_new_fault_and_consumed_call_counters(game,monkeypatch):
    c,sid,cap,actor,_=target_scene(game)
    state=engine._load_session_state(sid)
    state['config']['gmMode']='ai_gm'
    state['provider']={'provider':'openai','model':'gpt-6-luna'}
    persist(sid,state)
    before=deepcopy(state);calls=[]
    def unavailable(**kwargs):
        calls.append(kwargs['model'])
        raise providers.ProviderCallError('SYNTHETIC17_transport_unavailable')
    # External provider only. Native authority, provider-effect persistence,
    # generation guard, fault containment and game rollback remain real.
    monkeypatch.setattr(providers,'call_chat_provider',unavailable)
    # The shared legacy fixture has its own provider double; reconnect the
    # normal durable wrapper to the deliberate failing external double above.
    monkeypatch.setattr(engine,'call_chat_provider',lambda **kw:engine.durable_call_chat_provider(providers.call_chat_provider,**kw))
    result=command(c,sid,cap,'action',{'actorId':actor,'text':'Je quitte la place pour le Moulin.'})
    assert result.status_code==200,result.text
    after=engine._load_session_state(sid)
    assert calls
    assert after['lastResolution']['status']=='unconfirmed_mutation'
    assert after['lastResolution']['actionNotConsumed'] is True
    for key in ('location','objective','progress','threat','status'):
        assert after['scene'].get(key)==before['scene'].get(key)
    assert after['turn']==before['turn']
    assert after['runtimeTurnState']['actors'][actor]['currentBudgets']==before['runtimeTurnState']['actors'][actor]['currentBudgets']
    faults=after['runtimeFaultContainment']['recentEvents']
    assert any('SYNTHETIC17_transport_unavailable' in r.get('reason','') for r in faults)
    assert after['generationCostRuntime']['live']['calls']>before.get('generationCostRuntime',{}).get('live',{}).get('calls',0)
    assert engine._get_actor_by_id(after,actor).get('currentLocation')==engine._get_actor_by_id(before,actor).get('currentLocation')
