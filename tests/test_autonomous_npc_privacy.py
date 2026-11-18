"""Synthetic NPC hooks through native publishers and authorized RPG projection.
Run this module alone: all paths are fixed to a new temporary directory before
application imports. No supplier, live identity, data or service is consulted.
"""
import os,tempfile,json
from pathlib import Path
R=Path(tempfile.mkdtemp(prefix='talevyr-autonomous-npc-privacy-'))
os.environ.update(DB_PATH=str(R/'game.sqlite'),TALEVYR_BETA_ROOT=str(R/'control'),TALEVYR_BETA_SPACES=str(R/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(R/'transport'),TALEVYR_REGIE_DB=str(R/'regie.sqlite'),TALEVYR_CREDENTIALS_FILE=str(R/'no-credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1')
assert R.is_relative_to('/tmp') and 'talevyr-autonomous-npc-privacy-' in str(R)
import pytest
from test_talevyr_lot5_integration import game
from test_talevyr_lot7 import target_scene,persist
from branch_demo import engine,npc_runtime,providers


def marker_paths(value,marker,prefix='$'):
    if isinstance(value,dict):return [p for k,v in value.items() for p in marker_paths(v,marker,prefix+'.'+str(k))]
    if isinstance(value,list):return [p for i,v in enumerate(value) for p in marker_paths(v,marker,prefix+'['+str(i)+']')]
    return [prefix] if isinstance(value,str)and marker in value else []

def evidence(kind,frame,response,state,sync,gm,legacy):
    """Only explicit synthetic markers/flags, never full state or capabilities."""
    path=os.environ.get('TALEVYR_AUTONOMOUS_PRIVACY_PROOF')
    if not path:return
    p=Path(path);assert p.is_absolute()and not p.is_symlink()
    data=json.loads(p.read_text())if p.exists()else{'kind':'Synthetic isolated public-handler regression; no provider calls','cases':[]}
    marker='PRIVATE_SYNTHETIC_NPC_'+kind.upper()
    data['cases'].append({'source':'npc_incarnated_beat'if kind=='hook'else'npc_front_pressure','legacySharedRow':legacy,'gmCanonicalStatus':gm.status_code,'gmCanonicalRetainsPrivateMarker':marker in gm.text,'marker':marker,'status':response.status_code,'privateTextInNativeFrame':marker in json.dumps(frame),'privateTextInStoredHistory':marker in json.dumps(state['history']),'privateTextInPlayerResponse':marker in response.text,'playerLeakPaths':marker_paths(response.json(),marker),'syncStatus':sync.status_code,'syncLeakPaths':marker_paths(sync.json(),marker),'moduleOrigin':str(Path(engine.__file__).resolve()),'nativeFrameFields':sorted(frame),'responseSurface':'GET /api/play/sessions/{sid}/view with legitimate seat capability'})
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')


@pytest.mark.parametrize('kind',['hook','front'])
@pytest.mark.parametrize('legacy',[False,True])
def test_private_npc_director_hooks_are_not_published_as_player_exposition(game,monkeypatch,kind,legacy):
    c,sid,cap,aid,npc_id=target_scene(game)
    state=engine._load_session_state(sid);state['config']['language']='fr'
    npc=engine._get_actor_by_id(state,npc_id);npc_runtime.ensure_npc_runtime_state(state)
    marker='PRIVATE_SYNTHETIC_NPC_'+kind.upper()
    if kind=='hook':
        npc['npcFrame']['initiativeHooks']=[{'hookId':'qa-private-hook','kind':'warning','label':'Un geste visible','trigger':marker+' : en coulisse, le témoin dissimule une lettre.','gmUse':'Private director instructions, not an observed world event.'}]
        frame=npc_runtime.maybe_emit_npc_beat(state,npc_id=npc_id,source_actor_id=aid,source_actor_name='Alice',text='Bonjour.',signal='hostile',reason='return')
        assert frame is not None
        engine._append_npc_beat_history(state,frame)
    else:
        seed={'frontName':'Front synthétique','factionName':'Groupe synthétique','pressureVector':marker+' : favoriser secrètement une faction au prochain épisode.'}
        npc['frontProfileSeed']=seed
        for template in state.get('npcTemplates',[]):
            if template.get('id')==npc['npcFrame'].get('templateId'):template['frontProfileSeed']=seed
        frame=npc_runtime.maybe_emit_npc_front_beat(state,npc_id=npc_id,source_actor_id=aid,source_actor_name='Alice',text='Bonjour.',signal='neutral',reason='front')
        assert frame is not None
        engine._append_npc_front_history(state,frame)
    if legacy:
        # Reproduce the historical shared flag without changing a live campaign.
        state['history'][-1]['visibility']='shared'
    engine._append_history(state,engine._history_event('gm','MJ','PUBLIC_SYNTHETIC_OBSERVATION : le témoin pose sa tasse.',source='provider_synthetic_observation'))
    # This is initial test setup plus the real publication function, not an
    # invented provider statement or manually injected player-visible history.
    persist(sid,state)
    def no_supplier(**kwargs):raise AssertionError('A projection read must not infer')
    monkeypatch.setattr(providers,'call_chat_provider',no_supplier)
    monkeypatch.setattr(engine,'call_chat_provider',no_supplier)
    response=c.get('/api/play/sessions/'+sid+'/view',params={'actorId':aid},headers={'X-Table-Capability':cap})
    assert response.status_code==200,response.text
    sync=c.get('/api/play/sessions/'+sid+'/sync',headers={'X-Table-Capability':cap})
    assert sync.status_code==200,sync.text
    auth=c.post('/api/play/sessions/'+sid+'/authorize-manager',json={'managerCode':'manager-5'})
    assert auth.status_code==200,auth.text
    gm=c.get('/api/play/sessions/'+sid,headers={'X-Table-Capability':auth.json()['operatorCapability']['token']})
    assert gm.status_code==200,gm.text
    evidence(kind,frame,response,state,sync,gm,legacy)
    assert marker in gm.text, 'Authorized canonical diagnostics must retain private source'
    assert 'PUBLIC_SYNTHETIC_OBSERVATION'in response.text,'Ordinary observed fiction must not disappear'
    assert marker in json.dumps(engine._load_session_state(sid)), 'Private GM source must remain available canonically'
    assert marker not in json.dumps(sync.json()),'Private planning leaked through sync'
    assert marker not in response.text,'Private director planning was published as player exposition'
