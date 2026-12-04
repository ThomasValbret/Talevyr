"""RPG container entry: no network, no Docker API, only authenticated Unix-socket RPC."""
import os,json,secrets,asyncio,hashlib
from pathlib import Path
DATA=Path('/data');os.environ.update(DB_PATH=str(DATA/'game.sqlite'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_REGIE_DB=str(DATA/'diagnostics.sqlite'),TALEVYR_REGIE_RUN='beta-'+os.environ['TALEVYR_SPACE_ID'],TALEVYR_CREDENTIALS_FILE=str(DATA/'credentials.json'),TALEVYR_INFERENCE_PAUSED='1')
# Only the controlled private transport can unpause a funded engine. No key is installed.
if os.environ.get('TALEVYR_PROVIDER_SOCKET'):
    os.environ['TALEVYR_INFERENCE_PAUSED']='0'
from branch_demo import content,character_assets
from core import artifact_registry
content.USER_LIBRARY_ROOT=DATA/'library';character_assets.USER_ROOT=DATA/'library/characters';artifact_registry.REGISTRY_ROOT=DATA/'registry'
from main import app as inner
from fastapi import HTTPException,Request
from branch_demo import engine,regie
from branch_demo.session_authority import issue_capability
from fastapi.responses import JSONResponse

@inner.post('/__beta/capability')
async def cap(request:Request):
    b=await request.json();s=engine._load_session_state(b['session'])
    claim=next((c for c in s.get('tableSync',{}).get('seatClaims',[]) if c.get('seatId')==b['seat'] and c.get('actorId')==b['actor']),None)
    if claim and claim.get('betaAccount') and claim['betaAccount']!=b.get('account'):raise HTTPException(403,'Association de compte différente.')
    if not claim:raise HTTPException(403,'Siège non attribué.')
    return issue_capability(b['session'],role='player',seat_id=b['seat'],actor_id=b['actor'])
@engine.session_guard
def _command_status(session_id, command):
    from beta.native_status import command_status_snapshot
    return command_status_snapshot(session_id, command)

@inner.get('/__beta/command-status/{sid}')
def command_status(sid:str, command:str):
    # Guard below authenticates this private socket route. Never return result_json.
    try:return _command_status(sid, command)
    except KeyError:raise HTTPException(404,'Session introuvable.')

@inner.post('/__beta/contribution-context')
def contribution_context(body:dict):
    from beta.native_status import contribution_context_snapshot
    try:return contribution_context_snapshot(body['session'],body['actor'],body['type'],body.get('payload') or {})
    except KeyError:raise HTTPException(404,'Session introuvable.')
    except ValueError as exc:raise HTTPException(422,str(exc))

@inner.post('/__beta/contribution-receipt')
def contribution_receipt(body:dict):
    from beta.native_status import contribution_receipt_snapshot
    from branch_demo.session_authority import AuthorityError
    try:return contribution_receipt_snapshot(body['session'],body['command'],body['actor'],body['capability'])
    except KeyError:raise HTTPException(404,'Session introuvable.')
    except AuthorityError:raise HTTPException(403,'Reçu non autorisé pour ce personnage.')

@inner.post('/__beta/operator')
async def operator(request:Request):
    b=await request.json();return issue_capability(b['session'],role='operator')
@inner.get('/__beta/audit/{sid}')
def audit(sid:str,run:str='',step:str='',compact:bool=True):
    if len(run)>200 or len(step)>160:raise HTTPException(422,'Filtre de capture invalide.')
    data=regie.bundle(sid,run,compact=compact,step=step)
    data.pop('budget',None) # A party-scoped MJ audit does not reveal the space-wide guard.
    return data

@inner.post('/__beta/audit/{sid}/annotations')
async def audit_annotation(sid:str, request:Request):
    # Current party authority is checked in the control-plane, never inferred
    # from organization or funding. The Guard authenticates this private RPC.
    from beta.regie_portal import Annotation, record_annotation
    b=await request.json()
    return record_annotation(sid, Annotation(branch=sid, **b))

@inner.post('/__beta/costs')
async def cost_projection(request:Request):
    # This private RPC accepts only the control-plane's verified party lineage.
    # Same durable attempts and projector as the normal RPG routes, no new ledger.
    from branch_demo.ai_costs import projection
    b=await request.json()
    try:data=projection(b['session'],b.get('filters'),source_ids=b['sources'])
    except (ValueError,OverflowError):raise HTTPException(422,'Filtres invalides.')
    if b.get('attempt'):
        row=next((r for r in data['rows'] if r['attempt_id']==b['attempt']),None)
        if row is None:raise HTTPException(404,'Tentative introuvable.')
        return row
    data['canManage']=bool(b.get('manage'))
    return data

@inner.post('/__beta/finance-configure')
async def finance_configure(request:Request):
    b=await request.json();context=request.state.beta_context
    if not os.environ.get('TALEVYR_PROVIDER_SOCKET'):raise HTTPException(409,'Transport indisponible.')
    return _configure_financed(b['session'],b,context)

@engine.session_guard
def _configure_financed(sid,b,context):
    state=engine._load_session_state(sid)
    if state.get('meta',{}).get('betaContext',{}).get('party')!=context.get('party'):raise HTTPException(403,'Autre partie interdite.')
    signature=hashlib.sha256(json.dumps(b['policy'],sort_keys=True).encode()).hexdigest()
    if state.get('meta',{}).get('financingPolicy')==signature:
        tasks=(state.get('asyncPreparation') or {}).get('tasks') or {}
        if any(t.get('status')=='failed' for t in tasks.values()):
            # A new explicit prepare command retries only unfinished work.
            # Its previous command receipt and every paid attempt remain intact.
            engine._clear_provider_recovery_fault(state,reason='explicit_financed_preparation_retry')
            engine._reset_preparation_tasks_for_provider_recovery(state)
            usage=engine.ensure_generation_cost_runtime(state)['preGame']
            usage['allowanceBaselineCalls']=int(usage.get('calls') or 0)
            usage['allowanceBaselineTokens']=int(usage.get('requestedTokens') or 0)
            engine._persist_preparation_checkpoint(state)
            return {'configured':True,'reused':True,'unfinishedRequeued':True}
        return {'configured':True,'reused':True}
    # One accounted launch validation; no uncharged/global-key probe or fake token.
    # A human GM with AI companions need not finance scenario generation.
    probe_phase='world_foundry' if state.get('config',{}).get('worldWorkshop') else ('scenario_plan' if b['gmMode'] in ('ai_gm','all_ai_table','co_gm_ai_support','human_gm_ai_team') else 'companion_director')
    selected=b['policy'].get(probe_phase)
    if not isinstance(selected,dict) or not selected.get('model'):
        raise HTTPException(409,'Financement du rôle de validation manquant.')
    token=regie.CURRENT.set({'sid':sid,'command':b['command']+':provider-validation','phase':probe_phase,'step':b['command']+':validation','beta':context,'policy':regie.policy(probe_phase,b['policy'])})
    try:
        from branch_demo.providers import validate_provider_for_ai_mj, ProviderCallError
        try:
            probe=validate_provider_for_ai_mj(provider='openai',model=selected['model'],base_url='https://api.openai.com/v1')
        except ProviderCallError as exc:
            raise HTTPException(409,'Validation du fournisseur non aboutie.') from exc
    finally:regie.CURRENT.reset(token)
    if not isinstance(probe,dict) or probe.get('ok') is not True:
        raise HTTPException(409,'Validation du fournisseur non aboutie.')
    engine._apply_recovery_provider_to_runtime(state,provider='openai',model=selected['model'],base_url='https://api.openai.com/v1')
    state['config']['gmMode']=b['gmMode']
    # Preserve bootstrap profile (e.g. rich for AI parties). Replacing the whole
    # generationCostPolicy with only phases forced a silent fallback to balanced
    # budgets and burned prep allowance (lot20).
    prior=state.get('config',{}).get('generationCostPolicy')
    prior=prior if isinstance(prior,dict) else {}
    merged=dict(prior); merged['phases']=b['policy']
    if probe_phase=='companion_director':
        merged['preGame']={**(merged.get('preGame') or {}),'providerTasks':[]}
    if not merged.get('profile'):
        merged['profile']='rich' if b.get('gmMode') in ('ai_gm','co_gm_ai_support','human_gm_ai_team','all_ai_table') or int((state.get('config') or {}).get('aiPlayers') or 0)>0 else 'balanced'
    state['config']['generationCostPolicy']=merged
    state.setdefault('meta',{})['financingPolicy']=signature
    engine._persist_preparation_checkpoint(state)
    return {'configured':True,'probeAccounted':True}

@inner.post('/__beta/world-preview')
async def world_preview(request:Request):
    from branch_demo.world_library import generate_preview
    body=await request.json();ctx=request.state.beta_context
    if not ctx.get('account'):raise HTTPException(403,'Auteur requis.')
    try:return generate_preview(body['payload'],owner=ctx['account'])
    except (ValueError,TypeError,KeyError) as exc:raise HTTPException(422,str(exc))

@inner.post('/__beta/world-draft-publish')
async def world_draft_publish(request:Request):
    from branch_demo.world_library import publish_preview
    body=await request.json();ctx=request.state.beta_context
    try:return publish_preview(body['previewId'],owner=ctx['account'])
    except PermissionError as exc:raise HTTPException(403,str(exc))
    except (ValueError,KeyError) as exc:raise HTTPException(422,str(exc))

@engine.session_guard
def _world_authoring_state(sid,context,version=None):
    from branch_demo.world_library import world_review,publish_session_world
    state=engine._load_session_state(sid)
    if state.get('meta',{}).get('betaContext',{}).get('party')!=context.get('party'):raise HTTPException(403,'Autre partie interdite.')
    try:
        if version is None:return world_review(state)
        return publish_session_world(state,expected_version=version)
    except (ValueError,KeyError) as exc:raise HTTPException(422,str(exc))

@inner.post('/__beta/world-review')
async def review_world(request:Request):
    body=await request.json()
    return _world_authoring_state(body['session'],request.state.beta_context)

@inner.post('/__beta/world-publish')
async def publish_world(request:Request):
    body=await request.json()
    return _world_authoring_state(body['session'],request.state.beta_context,body['worldVersionId'])

# Root-controlled fixture only: explicitly labelled, never a browser-selectable provider.
if os.environ.get('TALEVYR_BETA_TEST_MODE')=='1' and not os.environ.get('TALEVYR_PROVIDER_SOCKET'):
    from qa.beta_provider import provider
    from branch_demo import providers
    engine.call_chat_provider=providers.call_chat_provider=provider

class Guard:
    def __init__(self,app):self.inner=app;self.token=Path('/run/secrets/bridge').read_text().strip();assert len(self.token)>=60, 'Invalid private bridge configuration';self.bootstrap_lock=asyncio.Lock()
    async def __call__(self,scope,receive,send):
        if scope['type']=='lifespan':return await self.inner(scope,receive,send)
        headers=dict(scope.get('headers',[]))
        if not secrets.compare_digest(headers.get(b'x-beta-bridge',b'').decode(),self.token):
            if scope['type']=='websocket':return await send({'type':'websocket.close','code':1008})
            return await JSONResponse({'detail':'Passerelle authentifiée requise.'},status_code=403)(scope,receive,send)
        scope.setdefault('state',{})['beta_context']={k:headers.get(('x-beta-'+k).encode(),b'').decode() for k in ['account','space','party']}
        scope['state']['beta_context']['contribution']=headers.get(b'x-contribution-id',b'').decode()[:80]
        if headers.get(b'x-beta-policy'):
            scope['state']['beta_context']['policy']=json.loads(headers[b'x-beta-policy'])
        if scope.get('path')=='/api/play/bootstrap' and scope.get('method')=='POST':
            async with self.bootstrap_lock:
                return await self.inner(scope,receive,send)
        return await self.inner(scope,receive,send)
app=Guard(inner)
(DATA/'identity.json').write_text(json.dumps({'sha':os.environ['TALEVYR_APP_SHA'],'space':os.environ['TALEVYR_SPACE_ID'],'pid':os.getpid(),'profile':'rpg','engine':engine.__file__,'engineSha256':hashlib.sha256(Path(engine.__file__).read_bytes()).hexdigest(),'syntheticSpace':os.environ.get('TALEVYR_BETA_TEST_MODE')=='1','simulation':os.environ.get('TALEVYR_BETA_TEST_MODE')=='1' and not os.environ.get('TALEVYR_PROVIDER_SOCKET'),'controlledTransport':bool(os.environ.get('TALEVYR_PROVIDER_SOCKET'))}))
