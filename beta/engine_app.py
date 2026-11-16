"""RPG container entry: no network, no Docker API, only authenticated Unix-socket RPC."""
import os,json,secrets,asyncio,hashlib
from pathlib import Path
DATA=Path('/data');os.environ.update(DB_PATH=str(DATA/'game.sqlite'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_REGIE_DB=str(DATA/'diagnostics.sqlite'),TALEVYR_REGIE_RUN='beta-'+os.environ['TALEVYR_SPACE_ID'],TALEVYR_CREDENTIALS_FILE=str(DATA/'credentials.json'),TALEVYR_INFERENCE_PAUSED='1')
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

@inner.post('/__beta/operator')
async def operator(request:Request):
    b=await request.json();return issue_capability(b['session'],role='operator')
@inner.get('/__beta/audit/{sid}')
def audit(sid:str):
    data=regie.bundle(sid)
    data.pop('budget',None) # A party-scoped MJ audit does not reveal the space-wide guard.
    return data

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

# Root-controlled fixture only: explicitly labelled, never a browser-selectable provider.
if os.environ.get('TALEVYR_BETA_TEST_MODE')=='1':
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
        if scope.get('path')=='/api/play/bootstrap' and scope.get('method')=='POST':
            async with self.bootstrap_lock:
                return await self.inner(scope,receive,send)
        return await self.inner(scope,receive,send)
app=Guard(inner)
(DATA/'identity.json').write_text(json.dumps({'sha':os.environ['TALEVYR_APP_SHA'],'space':os.environ['TALEVYR_SPACE_ID'],'pid':os.getpid(),'profile':'rpg','engine':engine.__file__,'engineSha256':hashlib.sha256(Path(engine.__file__).read_bytes()).hexdigest(),'simulation':os.environ.get('TALEVYR_BETA_TEST_MODE')=='1'}))
