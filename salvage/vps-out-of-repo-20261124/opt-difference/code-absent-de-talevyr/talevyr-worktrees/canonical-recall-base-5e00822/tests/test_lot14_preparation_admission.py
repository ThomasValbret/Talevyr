"""No clock/read/background fallback can consume beta's preparation choices."""
import copy
from branch_demo import engine,regie

def test_beta_preparation_waits_without_explicit_preparation_command():
    state={'meta':{'betaContext':{'party':'stable-party'}},'config':{'gmMode':'ai_gm'},'asyncPreparation':{'enabled':True,'status':'running','tasks':{'scenario_plan':{'status':'queued'}}}}
    original=copy.deepcopy(state)
    for ctx in [{},{'command':'user-bio','path':'/api/play/sessions/native/lobby/bio'},{'path':'/api/play/sessions/native/preparation/tick'},{'command':'read','path':'/api/play/sessions/native/view'}]:
        token=regie.CURRENT.set(ctx)
        try:assert engine._tick_async_preparation_state(state,force_complete=True) is False
        finally:regie.CURRENT.reset(token)
        assert state==original
