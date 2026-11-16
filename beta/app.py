"""Public beta portal. Organization is not narrative authority. Engine API denied by default."""
import json,os,secrets,time,uuid,re
from pathlib import Path
import httpx
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import JSONResponse,HTMLResponse,FileResponse,StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel,ConfigDict,Field
from beta import store as s
s.init();app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
BASE=os.environ.get('TALEVYR_BETA_URL','https://talevyr.intelmusic.tech');COOKIE='__Host-talevyr';CODE_ROOT=Path(__file__).resolve().parents[1]
# Private provenance written by the actual serving process, from loaded source paths.
import hashlib
(s.ROOT/'identity.json').write_text(json.dumps({'pid':os.getpid(),'sha':os.environ.get('TALEVYR_APP_SHA','development'),'modules':{str(CODE_ROOT/f):hashlib.sha256((CODE_ROOT/f).read_bytes()).hexdigest() for f in ['beta/app.py','beta/store.py','beta/game_bridge.js','beta/portal.html']}}))
class Body(BaseModel):model_config=ConfigDict(extra='forbid')
class Login(Body):name:str=Field(max_length=40);password:str=Field(max_length=256)
class Signup(Login):invitation:str=Field(default='',max_length=128)
class Activate(Body):code:str=Field(max_length=128);password:str=Field(max_length=256);kind:str='activation'
class Change(Body):oldPassword:str=Field(max_length=256);newPassword:str=Field(max_length=256)
class Named(Body):name:str=Field(min_length=1,max_length=100)
class Member(Body):user:str;role:str='player';active:bool=True
class Invite(Body):level:str='player';space:str='';hours:int=24
class AccountUpdate(Body):status:str;level:str='player'
class PartyCreate(Named):requestId:str;humanPlayers:int=Field(default=2,ge=1,le=4);settingGenre:str='fantasy'
class Command(Body):commandId:str=Field(min_length=8,max_length=80)
class Restore(Body):saveId:str

def user(req:Request):
    u=s.identity(req.cookies.get(COOKIE,''))
    if req.method not in ['GET','HEAD']:
        if not secrets.compare_digest(req.headers.get('X-Beta-CSRF',''),u['csrf']):raise HTTPException(403,'Protection de la requête : rechargez votre session.')
    return u

def admin(req):
    u=user(req);s.active(u)
    if not u['super']:raise HTTPException(403,'Superadministration requise.')
    return u
@app.middleware('http')
async def boundary(req,call_next):
    if not s.configured():return JSONResponse({'detail':'Administration indisponible. Intervention locale requise.'},status_code=503)
    if req.method not in ['GET','HEAD'] and (req.headers.get('origin')!=BASE or not req.headers.get('content-type','').startswith('application/json')):
        return JSONResponse({'detail':'Origine ou format non autorisé.'},status_code=403)
    response=await call_next(req);response.headers['Cache-Control']='no-store';response.headers['Referrer-Policy']='no-referrer';response.headers['X-Content-Type-Options']='nosniff';return response
@app.exception_handler(httpx.HTTPError)
async def unavailable(req,exc):return JSONResponse({'detail':'Espace temporairement indisponible. Vos données sont conservées.'},status_code=503)
@app.get('/')
def index():return FileResponse(CODE_ROOT/'beta/portal.html')
@app.get('/healthz')
def health():return {'status':'ok','beta':True,'sha':os.environ.get('TALEVYR_APP_SHA','development')}
@app.post('/api/beta/register')
def register(b:Signup,req:Request):
    s.throttle('signup:'+str(req.client.host),8);return s.register(b.name,b.password,b.invitation)
@app.post('/api/beta/login')
def login(b:Login,req:Request):
    s.throttle('login:'+str(req.client.host)+':'+b.name.casefold());s.throttle('login-ip:'+str(req.client.host),80)
    token,csrf,u=s.login(b.name,b.password);r=JSONResponse({'user':u,'csrf':csrf});r.set_cookie(COOKIE,token,secure=True,httponly=True,samesite='lax',max_age=43200,path='/');return r
@app.post('/api/beta/activate')
def activate(b:Activate,req:Request):
    s.throttle('activate:'+str(req.client.host),12)
    if b.kind not in ['activation','recovery']:raise HTTPException(422,'Activation inconnue.')
    pwh=s.password(b.password)
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');r=s.consume(c,b.code,b.kind);u=c.execute('SELECT * FROM users WHERE id=?',(r['target'],)).fetchone()
        if not u or u['status']=='suspended':raise HTTPException(403,'Compte suspendu ou indisponible.')
        c.execute("UPDATE users SET pwh=?,status=? WHERE id=?",(pwh,('active' if b.kind=='activation' or u['status']=='activation' else u['status']),u['id']));c.execute('UPDATE sessions SET revoked=1 WHERE user=?',(u['id'],));s.event(c,u['id'],'password_activation')
    return {'activated':True}
@app.get('/api/beta/me')
def me(req:Request):
    u=user(req)
    with s.db() as c:
        spaces=[dict(x) for x in c.execute('SELECT p.id,p.name,p.status,p.error,p.synthetic,m.role FROM spaces p JOIN memberships m ON p.id=m.space WHERE m.user=? AND m.active=1',(u['id'],))]
    return {'user':s.public(u),'csrf':u['csrf'],'spaces':spaces,'version':os.environ.get('TALEVYR_APP_SHA','development'),'limits':['Bêta : contributions concurrentes parfois refusées409; canaux privés distants non qualifiés.','Sans financement : aucune IA réelle. Ateliers et dépôt de clés non ouverts.']}
@app.post('/api/beta/logout')
def logout(req:Request):
    u=user(req)
    with s.db() as c:c.execute('UPDATE sessions SET revoked=1 WHERE hash=?',(s.digest(req.cookies[COOKIE]),))
    r=JSONResponse({'loggedOut':True});r.delete_cookie(COOKIE,path='/',secure=True,httponly=True,samesite='lax');return r
@app.post('/api/beta/password')
def change_password(b:Change,req:Request):
    u=user(req);s.throttle('password:'+u['id'],8)
    if not s.verify(b.oldPassword,u['pwh']):raise HTTPException(403,'Mot de passe actuel incorrect.')
    new=s.password(b.newPassword)
    with s.db() as c:c.execute('UPDATE users SET pwh=? WHERE id=?',(new,u['id']));c.execute('UPDATE sessions SET revoked=1 WHERE user=?',(u['id'],));c.execute("UPDATE codes SET revoked=1 WHERE target=? AND kind IN ('activation','recovery')",(u['id'],));s.event(c,u['id'],'password_changed')
    return {'reconnect':True}
@app.patch('/api/beta/preferences')
async def prefs(req:Request):
    u=user(req);b=await req.json()
    if set(b)-{'language'} or b.get('language') not in ['fr','en']:raise HTTPException(422,'Seule la langue initiale des nouvelles parties est réglable.')
    with s.db() as c:c.execute('UPDATE users SET preferences=? WHERE id=?',(json.dumps(b),u['id']))
    return b
@app.get('/api/beta/admin')
def accounts(req:Request):
    admin(req)
    with s.db() as c:
        return {'users':[s.public(x) for x in c.execute('SELECT * FROM users ORDER BY name')], 'invitations':[dict(x) for x in c.execute('SELECT hash,kind,target,level,space,expires,remaining,revoked FROM codes')],'spaces':[dict(x) for x in c.execute('SELECT id,owner,name,status,error,synthetic FROM spaces')]}
@app.patch('/api/beta/admin/users/{ident}')
def update_account(ident:str,b:AccountUpdate,req:Request):
    u=admin(req)
    if b.status not in ['active','pending','suspended'] or b.level not in ['player','manager']:raise HTTPException(422,'Statut non disponible.')
    with s.db() as c:
        target=c.execute('SELECT * FROM users WHERE id=?',(ident,)).fetchone()
        if not target:raise HTTPException(404,'Compte introuvable.')
        if target['super']:raise HTTPException(403,'Le propriétaire ne se suspend pas par ce parcours.')
        if target['status']=='activation' and b.status=='active' and not target['pwh']:raise HTTPException(409,'Le destinataire doit choisir son mot de passe par activation.')
        c.execute('UPDATE users SET status=?,level=? WHERE id=?',(b.status,b.level,ident))
        if b.status!='active':c.execute('UPDATE sessions SET revoked=1 WHERE user=?',(ident,));c.execute('UPDATE codes SET revoked=1 WHERE target=?',(ident,))
        s.event(c,u['id'],'account_authority_changed',payload={'target':ident,'status':b.status,'level':b.level})
    return {'updated':True}
@app.post('/api/beta/admin/invitations')
def invite(b:Invite,req:Request):
    u=admin(req)
    with s.db() as c:
        if b.space and not c.execute('SELECT 1 FROM spaces WHERE id=?',(b.space,)).fetchone():raise HTTPException(404,'Espace introuvable.')
        code=s.issue_code(c,'invite',level=b.level,space=b.space,hours=b.hours);s.event(c,u['id'],'invite_created')
    return {'code':code,'oneUse':True}
class PrepareAccount(Body):name:str;level:str='player';hours:int=24
@app.post('/api/beta/admin/accounts')
def prepare_account(b:PrepareAccount,req:Request):
    u=admin(req)
    if not re.fullmatch('[a-zA-Z0-9_.-]{3,40}',b.name):raise HTTPException(422,'Identifiant incorrect.')
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');ident=s.uid()
        try:c.execute("INSERT INTO users(id,name,status,level) VALUES (?,?,'activation',?)",(ident,b.name,b.level if b.level in ['player','manager'] else 'player'))
        except Exception:raise HTTPException(409,'Compte existant.')
        code=s.issue_code(c,'activation',ident,b.level,hours=b.hours);s.event(c,u['id'],'account_prepared',payload={'target':ident})
    return {'user':ident,'code':code}
@app.post('/api/beta/admin/recovery/{ident}')
def recover(ident:str,req:Request):
    u=admin(req)
    with s.db() as c:
        target=c.execute('SELECT * FROM users WHERE id=?',(ident,)).fetchone()
        if not target:raise HTTPException(404,'Compte introuvable.')
        code=s.issue_code(c,'recovery',ident,target['level']);c.execute('UPDATE sessions SET revoked=1 WHERE user=?',(ident,));s.event(c,u['id'],'recovery_issued',payload={'target':ident})
    return {'code':code}
@app.delete('/api/beta/admin/invitations/{reference}')
def revoke_code(reference:str,req:Request):
    u=admin(req)
    with s.db() as c:c.execute('UPDATE codes SET revoked=1 WHERE hash=?',(reference,));s.event(c,u['id'],'invite_revoked')
    return {'revoked':True}
@app.post('/api/beta/spaces')
def request_space(b:Named,req:Request):
    u=user(req);s.active(u)
    if u['level']!='manager':raise HTTPException(403,'Habilitation gestionnaire requise.')
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');old=c.execute('SELECT * FROM spaces WHERE owner=?',(u['id'],)).fetchone()
        if old:return {'id':old['id'],'status':old['status']}
        if c.execute('SELECT count(*) FROM spaces').fetchone()[0]>=4:raise HTTPException(409,'Capacité bêta atteinte; contactez Quentin.')
        ident=s.uid();c.execute('INSERT INTO spaces(id,owner,name,status,synthetic) VALUES (?,?,?,\'queued\',?)',(ident,u['id'],b.name,u['synthetic']));c.execute("INSERT INTO memberships VALUES (?,?,'owner',1)",(ident,u['id']));s.event(c,u['id'],'space_requested',ident)
    return {'id':ident,'status':'queued'}
@app.post('/api/beta/spaces/{space}/retry')
def retry(space:str,req:Request):
    u=user(req)
    with s.db() as c:
        s.membership(c,u,space,True);c.execute("UPDATE spaces SET status='queued',error='' WHERE id=? AND status='failed'",(space,))
    return {'queued':True}
@app.get('/api/beta/spaces/{space}')
def space_detail(space:str,req:Request):
    u=user(req)
    with s.db() as c:
        m=s.membership(c,u,space);p=c.execute('SELECT id,name,status,error,synthetic FROM spaces WHERE id=?',(space,)).fetchone();manager=m['role'] in ['owner','organizer']
        parties=[dict(x) for x in c.execute('SELECT id,name,status FROM parties WHERE space=? AND (? OR id IN (SELECT party FROM participants WHERE user=? AND active=1))',(space,manager,u['id']))]
        members=[dict(x) for x in c.execute('SELECT u.id,u.name,m.role,m.active FROM memberships m JOIN users u ON u.id=m.user WHERE m.space=?',(space,))] if manager else []
    return {'space':dict(p),'role':m['role'],'parties':parties,'members':members,'funding':'SIMULATION fournisseur, aucun appel réel' if p['synthetic'] else 'Aucun financement IA. Préparation locale et règles disponibles; IA et BYOK suspendus.'}
@app.put('/api/beta/spaces/{space}/members')
def update_member(space:str,b:Member,req:Request):
    u=user(req)
    if b.role not in ['organizer','player']:raise HTTPException(422,'Rôle non disponible.')
    with s.db() as c:
        s.membership(c,u,space,True);owner=c.execute('SELECT owner FROM spaces WHERE id=?',(space,)).fetchone()['owner']
        if b.user==owner:raise HTTPException(403,'Le propriétaire reste membre de son espace.')
        target=c.execute('SELECT * FROM users WHERE id=?',(b.user,)).fetchone()
        if not target or target['status']!='active':raise HTTPException(403,'Compte globalement validé requis.')
        c.execute('INSERT INTO memberships VALUES (?,?,?,?) ON CONFLICT(space,user) DO UPDATE SET role=excluded.role,active=excluded.active',(space,b.user,b.role,int(b.active)));s.event(c,u['id'],'membership_changed',space,payload={'target':b.user,'active':b.active,'role':b.role})
    return {'updated':True}

def backend(space,path,method='GET',body=None,headers=None,context=None):
    # Space ids originate in the control DB; no path/host/command supplied by the browser.
    uuid.UUID(space);root=s.SPACES_ROOT/space
    with s.db() as db:
        state=db.execute('SELECT status FROM spaces WHERE id=?',(space,)).fetchone()
    if not state or state['status']!='ready':raise HTTPException(503,'Espace en préparation, maintenance ou indisponible.')
    token=(root/'bridge').read_text().strip()
    with httpx.Client(transport=httpx.HTTPTransport(uds=str(root/'run/engine.sock')),base_url='http://engine',timeout=90) as c:
        return c.request(method,path,json=body,headers={'X-Beta-Bridge':token,**(headers or {}),**{'X-Beta-'+k:v for k,v in (context or {}).items()}})
def checked(r):
    if r.status_code>=400:
        if r.status_code in [401,403,404,409,422]:raise HTTPException(r.status_code,r.json().get('detail','Opération refusée.'))
        raise HTTPException(503,'Le moteur est indisponible; aucune donnée abandonnée.')
    return r.json()
def call_party(p,suffix,method='GET',body=None,cap=None,headers=None,u=None):
    return backend(p['space'],'/api/play/sessions/'+p['native']+suffix,method,body,{'X-Table-Capability':cap or p['op'],**(headers or {})},{'account':u['id'] if u else '', 'space':p['space'],'party':p['id']})
@app.post('/api/beta/spaces/{space}/parties')
def create_party(space:str,b:PartyCreate,req:Request):
    u=user(req)
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');s.membership(c,u,space,True);sp=c.execute('SELECT * FROM spaces WHERE id=?',(space,)).fetchone()
        if sp['status']!='ready':raise HTTPException(409,'Espace en préparation; réessayez quand il sera disponible.')
        old=c.execute('SELECT * FROM parties WHERE space=? AND request_id=?',(space,b.requestId)).fetchone()
        if old:
            if old['native']:return {'id':old['id'],'status':old['status']}
            ident=old['id'];join=old['join_code']
        else:
            ident=s.uid();join=secrets.token_urlsafe(32)
            c.execute('INSERT INTO parties VALUES (?,?,?,?,?,?,?,?,?)',(ident,space,b.name,'','',join,'creating',u['id'],b.requestId))
            c.execute('INSERT INTO participants(party,user) VALUES (?,?)',(ident,u['id']))
            c.execute('INSERT INTO party_setup VALUES (?,?)',(ident,json.dumps({**b.model_dump(),'language':json.loads(u['preferences']).get('language','fr')})))
            s.event(c,u['id'],'party_creation_reserved',space,ident)
    # The UUID and request key are durable before sending to the engine. A lost
    # response is recovered by the engine's canonical betaContext, not a new game.
    with s.db() as c:
        setup=json.loads(c.execute('SELECT payload FROM party_setup WHERE party=?',(ident,)).fetchone()[0])
    cfg={'campaignName':setup['name'],'humanPlayers':setup['humanPlayers'],'aiPlayers':0,'settingGenre':setup['settingGenre'],'scenarioMode':'generate','language':setup['language'],'gmMode':'human_gm','stagedLaunch':True,'asyncPreparationSpeed':'slow','setupVoteCategories':[],'embeddingPlan':{'enabled':False},'managerCode':secrets.token_urlsafe(32),'joinCode':join,'seed':time.time_ns()%10000000}
    result=checked(backend(space,'/api/play/bootstrap','POST',cfg,context={'account':u['id'],'space':space,'party':ident}))
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');s.membership(c,u,space,True)
        c.execute("UPDATE parties SET native=?,op=?,status='preparation' WHERE id=? AND native=''",(result['sessionId'],result['operatorCapability']['token'],ident));c.execute('INSERT OR IGNORE INTO party_sources VALUES (?,?)',(ident,result['sessionId']));s.event(c,u['id'],'party_created',space,ident)
    return {'id':ident,'status':'preparation'}
@app.get('/api/beta/spaces/{space}/parties/{party}')
def party_detail(space:str,party:str,req:Request):
    u=user(req);p,m=s.party_access(u,space,party)
    with s.db() as c:
        organize=c.execute("SELECT 1 FROM memberships WHERE space=? AND user=? AND active=1 AND role IN ('owner','organizer')",(space,u['id'])).fetchone() is not None
        participants=[dict(x) for x in c.execute('SELECT u.id,u.name,m.active FROM participants m JOIN users u ON u.id=m.user WHERE m.party=?',(party,))] if organize else []
        saves=[dict(x) for x in c.execute('SELECT id,slot,created FROM saves WHERE party=? ORDER BY created DESC',(party,))]
    return {'id':party,'name':p['name'],'status':p['status'],'organize':organize,'participant':bool(m),'participants':participants,'saves':saves}
@app.put('/api/beta/spaces/{space}/parties/{party}/participants')
def participants(space:str,party:str,b:Member,req:Request):
    u=user(req);p,_=s.party_access(u,space,party,organize=True)
    with s.db() as c:
        target=c.execute('SELECT * FROM users WHERE id=?',(b.user,)).fetchone()
        if not target:raise HTTPException(404,'Compte introuvable.')
        s.membership(c,dict(target),space)
        c.execute('INSERT INTO participants(party,user,active) VALUES (?,?,?) ON CONFLICT(party,user) DO UPDATE SET active=excluded.active',(party,b.user,int(b.active)));s.event(c,u['id'],'participation_changed',space,party,{'target':b.user,'active':b.active})
    return {'updated':True}
@app.post('/api/beta/spaces/{space}/parties/{party}/invitations')
def party_invitation(space:str,party:str,req:Request):
    u=user(req);s.party_access(u,space,party,organize=True)
    with s.db() as c:code=s.issue_code(c,'party',target=party,space=space);s.event(c,u['id'],'party_invite_created',space,party)
    return {'code':code}
class Redeem(Body):code:str=Field(max_length=128)
@app.post('/api/beta/redeem')
def redeem(b:Redeem,req:Request):
    u=user(req);s.active(u);s.throttle('redeem:'+u['id'])
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');r=s.consume(c,b.code,'party');c.execute("INSERT INTO memberships VALUES (?,?,'player',1) ON CONFLICT(space,user) DO UPDATE SET active=1",(r['space'],u['id']));c.execute('INSERT INTO participants(party,user) VALUES (?,?) ON CONFLICT(party,user) DO UPDATE SET active=1',(r['target'],u['id']));s.event(c,u['id'],'party_invite_redeemed',r['space'],r['target'])
    return {'space':r['space'],'party':r['target']}
@app.post('/api/beta/spaces/{space}/parties/{party}/prepare')
def prepare(space:str,party:str,req:Request):
    u=user(req);p,_=s.party_access(u,space,party,organize=True);result=checked(call_party(p,'/preparation/tick','POST',{'forceComplete':True},u=u))
    # No GM output in the organization projection.
    progress=result.get('asyncPreparation',{});safe={k:progress.get(k) for k in ['status','percent','completedTaskCount','totalTaskCount','guidance']}
    phase=checked(call_party(p,'',u=u))['state']['lobby']['phase']
    status=p['status'] if p['status'] in ['pause','recruitment'] else ('playable' if phase=='in_play' else 'preparation')
    with s.db() as c:
        c.execute("UPDATE parties SET status=? WHERE id=?",(status,party));s.event(c,u['id'],'preparation_requested',space,party)
    return safe

@app.post('/api/beta/spaces/{space}/parties/{party}/launch')
def launch(space:str,party:str,req:Request):
    u=user(req);p,_=s.party_access(u,space,party,organize=True)
    checked(call_party(p,'/preparation/tick','POST',{'forceComplete':True},u=u))
    current=checked(call_party(p,'',u=u))
    checked(call_party(p,'/lobby/advance','POST',{'phase':'in_play','managerCode':current['state']['lobby']['managerCode']},u=u))
    with s.db() as c:c.execute("UPDATE parties SET status='playable' WHERE id=?",(party,));s.event(c,u['id'],'party_opened',space,party)
    return {'status':'playable'}

class PartyState(Body):status:str
@app.patch('/api/beta/spaces/{space}/parties/{party}/status')
def party_status(space:str,party:str,b:PartyState,req:Request):
    u=user(req);s.party_access(u,space,party,organize=True)
    if b.status not in ['pause','recruitment']:raise HTTPException(422,'Utilisez le lancement pour ouvrir la partie.')
    with s.db() as c:c.execute('UPDATE parties SET status=? WHERE id=?',(b.status,party));s.event(c,u['id'],'party_status_changed',space,party,{'status':b.status})
    return {'status':b.status}

def player_context(u,space,party):
    p,m=s.party_access(u,space,party,play=True)
    if m['cap']:return p,m
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');current=c.execute('SELECT * FROM participants WHERE party=? AND user=?',(party,u['id'])).fetchone()
        if current['cap']:return p,dict(current)
        if current['seat']:
            result=checked(backend(space,'/__beta/capability','POST',{'session':p['native'],'seat':current['seat'],'actor':current['actor']}));seat=current['seat'];actor=current['actor'];cap=result['token']
        else:
            result=checked(call_party(p,'/lobby/join','POST',{'seatName':u['name'],'password':p['join_code']},u=u));seat=result['joinedSeatId'];actor=result['joinedActorId'];cap=result['playerCapability']['token']
        c.execute('UPDATE participants SET seat=?,actor=?,cap=? WHERE party=? AND user=?',(seat,actor,cap,party,u['id']))
    return p,{'seat':seat,'actor':actor,'cap':cap}
PLAYER_GET={'/view','/sync','/lobby','/memory','/memory/search','/canonical-consequences','/turn/stream'}
PLAYER_POST={'/action','/roll','/roll-request','/arbitrate-intent','/reaction','/advance-ai','/conversation/continue','/turn/skip','/clarification/vote-skip','/table/free-roll-share','/lobby/bio','/lobby/ready','/lobby/chat','/lobby/character/preview','/lobby/character/save','/round/question','/round/share','/round/yield','/character/ability'}
@app.api_route('/api/beta/spaces/{space}/parties/{party}/engine/{path:path}',methods=['GET','POST','PATCH','DELETE'])
async def proxy(space:str,party:str,path:str,req:Request):
    u=user(req);p,_=s.party_access(u,space,party)
    if any(x in ('.','..') for x in path.split('/')) or '\\' in path or '%' in path:raise HTTPException(403,'Chemin non autorisé.')
    if path=='api/play/catalog' and req.method=='GET':return checked(backend(space,'/api/play/catalog'))
    prefix='api/play/sessions/'+p['native'];suffix=path[len(prefix):] if path.startswith(prefix+'/') else ''
    cost=bool(re.fullmatch(r'/ai-costs/(?:overview|roles|models|journal|export\.json|attempts/[a-f0-9]{32})',suffix)) or suffix=='/ai-cost-sharing'
    organization=False
    m=None
    if cost:
        try:s.party_access(u,space,party,organize=True);organization=True
        except HTTPException:pass
        if req.method=='PATCH' and (suffix!='/ai-cost-sharing' or not organization):raise HTTPException(403,'Organisation requise.')
        if req.method not in ['GET','PATCH']:raise HTTPException(403,'Opération non exposée.')
    elif not ((req.method=='GET' and suffix in PLAYER_GET) or (req.method=='POST' and suffix in PLAYER_POST)):
        raise HTTPException(403,'Cette fonction ne fait pas partie de votre espace de jeu.')
    if cost and not organization:
        with s.db() as c:policy=c.execute('SELECT cost_sharing FROM party_policy WHERE party=?',(party,)).fetchone()
        if not policy or not policy[0]:raise HTTPException(403,'Le partage des coûts est désactivé.')
    if not organization:p,m=await run_in_threadpool(player_context,u,space,party)
    if suffix=='/turn/stream' and req.method=='GET':
        return await relay_stream(req,u,p,m)
    if req.method!='GET' and p['status'] in ['pause','recruitment']:raise HTTPException(409,'Partie en pause ou recrutement; aucune conséquence engagée.')
    body=await req.json() if req.method!='GET' else None
    if isinstance(body,dict):
        if body.get('actorId') and (not m or body['actorId']!=m['actor']):raise HTTPException(403,'Autre personnage interdit.')
        if body.get('seatId') and (not m or body['seatId']!=m['seat']):raise HTTPException(403,'Autre siège interdit.')
    query=dict(req.query_params)
    if query.get('actorId') and (not m or query['actorId']!=m['actor']):raise HTTPException(403,'Autre personnage interdit.')
    if query.get('seatId') and (not m or query['seatId']!=m['seat']):raise HTTPException(403,'Autre siège interdit.')
    if suffix=='/view':query.update(actorId=m['actor'],seatId=m['seat'])
    headers={k:req.headers[k] for k in ['X-Command-Id','X-Expected-Revision'] if k in req.headers}
    from urllib.parse import urlencode
    if req.method!='GET':s.throttle('game-write:'+u['id'],60,60)
    if cost and req.method=='GET':
        with s.db() as c:
            sources=[row[0] for row in c.execute('SELECT native FROM party_sources WHERE party=?',(party,))]
        data=checked(await run_in_threadpool(backend,space,'/__beta/costs','POST',{'session':p['native'],'sources':list(set(sources+[p['native']])),'filters':query,'manage':organization,'attempt':suffix.split('/')[-1] if '/attempts/' in suffix else None}))
    else:
        response=await run_in_threadpool(call_party,p,suffix+('?' + urlencode(query) if query else ''),req.method,body,cap=p['op'] if organization else m['cap'],headers=headers,u=u)
        data=checked(response)
    if cost:
        if req.method=='GET' and 'sharingEnabled' in data:
            with s.db() as c:policy=c.execute('SELECT cost_sharing FROM party_policy WHERE party=?',(party,)).fetchone()
            data['sharingEnabled']=bool(policy and policy[0])
        if suffix=='/ai-cost-sharing' and req.method=='PATCH':
            with s.db() as c:
                c.execute('INSERT INTO party_policy VALUES (?,?) ON CONFLICT(party) DO UPDATE SET cost_sharing=excluded.cost_sharing',(party,int(data.get('sharingEnabled',False))))
                s.event(c,u['id'],'cost_sharing_changed',space,party,{'enabled':bool(data.get('sharingEnabled',False))})
        from branch_demo.regie import clean
        data=clean(data)
        def strip(x):
            if isinstance(x,dict):return {k:strip(v) for k,v in x.items() if k!='regie_href'}
            if isinstance(x,list):return [strip(v) for v in x]
            return x
        data=strip(data)
    return data

async def relay_stream(req,u,p,m):
    root=s.SPACES_ROOT/p['space']
    client=httpx.AsyncClient(transport=httpx.AsyncHTTPTransport(uds=str(root/'run/engine.sock')),base_url='http://engine',timeout=15)
    request=client.build_request('GET','/api/play/sessions/'+p['native']+'/turn/stream',params=dict(req.query_params),headers={'X-Beta-Bridge':(root/'bridge').read_text().strip(),'X-Table-Capability':m['cap']})
    response=await client.send(request,stream=True)
    if response.status_code!=200:
        await response.aclose();await client.aclose();raise HTTPException(403,'Flux non autorisé.')
    async def chunks():
        try:
            async for chunk in response.aiter_bytes():
                try:
                    current=s.identity(req.cookies.get(COOKIE,''));s.party_access(current,p['space'],p['id'],play=True)
                except HTTPException:
                    yield b'event: error\ndata: {"detail":"Acces revoque"}\n\n';return
                yield chunk
        finally:await response.aclose();await client.aclose()
    return StreamingResponse(chunks(),media_type='text/event-stream')

@app.post('/api/beta/spaces/{space}/parties/{party}/save')
def save(space:str,party:str,b:Command,req:Request):
    u=user(req);p,m=s.party_access(u,space,party,play=True);ident=str(uuid.uuid5(uuid.NAMESPACE_URL,party+':'+b.commandId))
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');old=c.execute('SELECT * FROM saves WHERE id=?',(ident,)).fetchone()
        if old:return {'id':ident,'slot':old['slot']}
        current=checked(call_party(p,'',u=u));rev=current['authority']['revision'];slot='beta-'+ident
        result=checked(call_party(p,'/save','POST',{'slotName':slot},headers={'X-Command-Id':b.commandId,'X-Expected-Revision':str(rev)},u=u))
        c.execute('INSERT INTO saves VALUES (?,?,?,?,?)',(ident,party,result['sessionId'],slot,time.time()));c.execute('INSERT OR IGNORE INTO party_sources VALUES (?,?)',(party,p['native']));s.event(c,u['id'],'game_saved',space,party)
    return {'id':ident,'slot':slot}
@app.post('/api/beta/spaces/{space}/parties/{party}/restore')
def restore(space:str,party:str,b:Restore,req:Request):
    u=user(req);p,_=s.party_access(u,space,party,organize=True)
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');saved=c.execute('SELECT * FROM saves WHERE id=? AND party=?',(b.saveId,party)).fetchone()
        if not saved:raise HTTPException(404,'Sauvegarde introuvable.')
        result=checked(call_party(p,'/load-slot','POST',{'slotName':saved['slot'],'sessionId':saved['native']},u=u))
        # Saved fiction has NO authority over the control-plane memberships or sessions.
        oldop=checked(backend(space,'/__beta/operator','POST',{'session':result['sessionId']}))
        c.executemany('INSERT OR IGNORE INTO party_sources VALUES (?,?)',[(party,p['native']),(party,result['sessionId'])]);
        c.execute('UPDATE parties SET native=?,op=? WHERE id=?',(result['sessionId'],oldop['token'],party));c.execute("UPDATE participants SET cap='' WHERE party=?",(party,));s.event(c,u['id'],'fiction_restored',space,party)
    return {'restored':True}
class GM(Body):user:str;active:bool=True
@app.put('/api/beta/admin/parties/{party}/gm')
def grant_gm(party:str,b:GM,req:Request):
    u=admin(req)
    with s.db() as c:
        p=c.execute('SELECT space FROM parties WHERE id=?',(party,)).fetchone();target=c.execute('SELECT * FROM users WHERE id=?',(b.user,)).fetchone()
        if not p or not target:raise HTTPException(404,'Partie ou compte introuvable.')
        s.membership(c,dict(target),p['space'])
        c.execute('INSERT INTO gm VALUES (?,?,?) ON CONFLICT(party,user) DO UPDATE SET active=excluded.active',(party,b.user,int(b.active)));s.event(c,u['id'],'human_gm_grant',party=party,payload={'target':b.user,'active':b.active})
    return {'updated':True}
@app.get('/api/beta/spaces/{space}/parties/{party}/audit')
def audit(space:str,party:str,req:Request):
    u=user(req);s.active(u)
    with s.db() as c:
        p=c.execute('SELECT * FROM parties WHERE id=? AND space=?',(party,space)).fetchone()
        if not p:raise HTTPException(404,'Partie introuvable.')
        if not u['super']:
            s.membership(c,u,space)
            if not c.execute('SELECT 1 FROM gm WHERE party=? AND user=? AND active=1',(party,u['id'])).fetchone():raise HTTPException(403,'Habilitation MJ distincte requise.')
        s.event(c,u['id'],'narrative_audit_read',space,party)
    return checked(backend(space,'/__beta/audit/'+p['native']))

# Assets are code, not data. No credentials, volumes or legacy APIs are statically mounted.
app.mount('/play-assets',StaticFiles(directory=CODE_ROOT/'branch_demo_static/play-assets'),name='assets')
@app.get('/play',response_class=HTMLResponse)
def play(req:Request,space:str,party:str):
    u=user(req);p,m=player_context(u,space,party)
    sp=space_detail(space,req)['space']
    # Full navigation/context boundary; subsequent requests remain bound to this immutable pair.
    bootstrap={'space':space,'party':party,'native':p['native'],'seat':m['seat'],'actor':m['actor'],'spaceName':sp['name'],'partyName':p['name'],'synthetic':bool(sp['synthetic'])}
    page=(CODE_ROOT/'branch_demo_static/table.html').read_text()
    script=(CODE_ROOT/'beta/game_bridge.js').read_text().replace('/*CONTEXT*/',json.dumps(bootstrap).replace('<','\\u003c'))
    return HTMLResponse(page.replace('<head>','<head><script>'+script+'</script>',1))
@app.get('/costs',response_class=HTMLResponse)
def costs(req:Request,space:str,party:str):
    u=user(req)
    try:p,_=s.party_access(u,space,party,organize=True);m={'seat':'','actor':''}
    except HTTPException:
        p,m=player_context(u,space,party)
        with s.db() as c:policy=c.execute('SELECT cost_sharing FROM party_policy WHERE party=?',(party,)).fetchone()
        if not policy or not policy[0]:return HTMLResponse('<html lang="fr"><h1>Partage des coûts désactivé</h1><p>Le gestionnaire peut autoriser cette consultation.</p><a href="/">Retour au portail</a></html>',status_code=403)
    page=(CODE_ROOT/'branch_demo_static/ai-costs.html').read_text()
    page=page.replace("'?session='+encodeURIComponent(s.campaign)+'&view='+view", "'?space="+space+"&party="+party+"&view='+view")
    context={'space':space,'party':party,'native':p['native'],'seat':m['seat'],'actor':m['actor'],'costs':True,'synthetic':bool(space_detail(space,req)['space']['synthetic'])}
    script=(CODE_ROOT/'beta/game_bridge.js').read_text().replace('/*CONTEXT*/',json.dumps(context).replace('<','\\u003c'))
    return HTMLResponse(page.replace('<script>','<script>'+script+'</script><script>',1))
