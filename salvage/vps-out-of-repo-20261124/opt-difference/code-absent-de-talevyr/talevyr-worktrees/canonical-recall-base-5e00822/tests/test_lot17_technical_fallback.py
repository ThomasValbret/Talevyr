"""Service unavailability cannot author danger or consume an unresolved action."""
import os,tempfile
from pathlib import Path
RUN=Path(tempfile.mkdtemp(prefix='talevyr-lot17-neutral-fallback-'))
os.environ.update(DB_PATH=str(RUN/'game.sqlite'),TALEVYR_BETA_ROOT=str(RUN/'control'),TALEVYR_REGIE_DB=str(RUN/'diagnostics.sqlite'),TALEVYR_CREDENTIALS_FILE=str(RUN/'no-credentials.json'),TALEVYR_INFERENCE_PAUSED='1',TALEVYR_SERVER_PROFILE='rpg')
from copy import deepcopy
import pytest
from test_talevyr_lot5_integration import game
from test_talevyr_lot7 import target_scene,command,persist
from branch_demo import engine,providers
from branch_demo.session_authority import authority_snapshot


@pytest.mark.parametrize('language,expression,error',[
    ('fr','declared_intent','HTTP 429 — SYNTHETIC_TECHNICAL17'),
    ('fr','roleplay_utterance','Envoi engagé, usage non établi ; SYNTHETIC_TECHNICAL17'),
    ('en','declared_intent','HTTP 429 — SYNTHETIC_TECHNICAL17'),
])
def test_outage_has_neutral_notice_and_preserves_unresolved_freeform_action(game,monkeypatch,language,expression,error):
    c,sid,cap,actor,_=target_scene(game)
    state=engine._load_session_state(sid)
    state['config'].update(gmMode='ai_gm',language=language)
    state['scene'].update(danger='',threat=0,progress=0,status='active')
    state['provider']={'provider':'openai','model':'gpt-6-luna'}
    persist(sid,state);before=deepcopy(state);calls=[]
    def unavailable(**kwargs):
        calls.append(kwargs['model']);raise providers.ProviderCallError(error)
    monkeypatch.setattr(providers,'call_chat_provider',unavailable)
    monkeypatch.setattr(engine,'call_chat_provider',lambda **kw:engine.durable_call_chat_provider(providers.call_chat_provider,**kw))
    text='Je souhaite comprendre les engagements déjà pris, sans décider pour mes compagnons.' if language=='fr' else 'I want to understand the commitments already made, without deciding for my companions.'
    request={'actorId':actor,'text':text,'expressionClass':expression}
    starting_revision=authority_snapshot(sid)['revision']
    result=command(c,sid,cap,'action',request)
    assert result.status_code==200,result.text
    assert 'SYNTHETIC_TECHNICAL17' not in result.text
    after=engine._load_session_state(sid);assert calls
    for key in ('location','objective','danger','threat','progress','status'):assert after['scene'].get(key)==before['scene'].get(key)
    assert after['turn']==before['turn']
    assert after['runtimeTurnState']['actors'][actor]['currentBudgets']==before['runtimeTurnState']['actors'][actor]['currentBudgets']
    assert after.get('worldMemory')==before.get('worldMemory')
    if expression=='declared_intent':
        assert after['lastResolution']['phase']=='technical_failure'
        assert after['lastResolution']['status']=='unconfirmed_response'
        assert after['lastResolution']['actionNotConsumed'] is True
    new=after['history'][len(before['history']):]
    gm=[r for r in new if r.get('type')=='gm']
    assert gm and any('contribution' in r.get('text','') for r in gm)
    assert not any('SYNTHETIC_TECHNICAL17' in r.get('text','') for r in new)
    assert not any('Repli runtime' in r.get('text','') or 'pression en cours' in r.get('text','') or 'décision nette' in r.get('text','') for r in new)
    assert not any(r.get('source')=='physical_world_exposition' or r.get('details',{}).get('messageClass')=='physical_resolution' for r in new)
    assert sum(r.get('type') in ('player','human') and r.get('text')==text for r in new)==1
    assert 'SYNTHETIC_TECHNICAL17' in str(after.get('runtimeFaultContainment'))
    call_count=len(calls)
    replay=c.post('/api/play/sessions/'+sid+'/action',json=request,headers={'X-Table-Capability':cap,'X-Command-Id':result.json()['authority']['commandId'],'X-Expected-Revision':str(starting_revision)})
    assert replay.status_code==200 and replay.json()['authority']['duplicate'] is True
    assert len(calls)==call_count and engine._load_session_state(sid)['history']==after['history']


@pytest.mark.parametrize('language',['fr','en'])
def test_neutral_notice_never_exposes_private_anchor_or_technical_error(language):
    state={'config':{'language':language},'scene':{'danger':''}}
    text=engine._minimum_continuity_text_from_state(state,anchor={'worldTitle':'PRIVATE_WORLD17','scenarioTitle':'PRIVATE_SCENARIO17','danger':'PRIVATE_DANGER17','actionText':'PRIVATE_CHOICE17'},failure_reason='PRIVATE_TECHNICAL17')
    assert 'PRIVATE_' not in text
    assert 'contribution' in text
    assert 'pression' not in text and 'pressure' not in text
