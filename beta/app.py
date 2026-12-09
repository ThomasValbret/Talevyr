"""Public beta portal. Organization is not narrative authority. Engine API denied by default."""
import json,os,secrets,time,uuid,re
from pathlib import Path
from typing import Literal
import httpx
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import JSONResponse,HTMLResponse,FileResponse,StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel,ConfigDict,Field,model_validator
from beta import store as s
from beta.operations import operation
s.init();app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
COOKIE='__Host-talevyr';CODE_ROOT=Path(__file__).resolve().parents[1]
def _public_base():
    # Read at request time so an early import cannot freeze the wrong origin.
    return os.environ.get('TALEVYR_BETA_URL','https://talevyr.intelmusic.tech')
BASE=_public_base()  # default for callers that still expect a module constant
# Attestation is published only by an authorized serving process (see serving_identity).
# Module import, TestClient and admin CLIs must not overwrite the live identity file.
from beta.serving_identity import publish_portal_identity
@app.on_event('startup')
def _publish_serving_identity():
    publish_portal_identity(root=s.ROOT, code_root=CODE_ROOT)
class Body(BaseModel):model_config=ConfigDict(extra='forbid')
class Login(Body):name:str=Field(max_length=40);password:str=Field(max_length=256)
class Signup(Login):invitation:str=Field(default='',max_length=128)
class Activate(Body):code:str=Field(max_length=128);password:str=Field(max_length=256);kind:str='activation'
class Change(Body):oldPassword:str=Field(max_length=256);newPassword:str=Field(max_length=256)
class Named(Body):name:str=Field(min_length=1,max_length=100)
class Member(Body):user:str;role:str='player';active:bool=True;transition:str|None=None
class Invite(Body):level:str='player';space:str='';hours:int=24
class AccountUpdate(Body):status:str|None=None;level:str|None=None
CREATION_PATHS=Literal['rapide','guide','avance']
CHARACTER_PROVISION=Literal['biography_free','rules_explicit','pregenerated_optional','pregenerated_imposed','gm_curated','ai_assisted']
GM_MODES=Literal['human_gm','human_facilitated','ai_gm','co_gm_ai_support','human_gm_ai_team','all_ai_table']
SETTING_GENRES=Literal['','unspecified','fantasy','science_fiction','realistic','cyberpunk','steampunk','hard_science','grim_fantasy','transhuman_scifi','grim_scifi','mythos_horror','urban_gothic']
CHOICE_MODE=Literal['automatic','manager_choice','random','player_vote']
ACTIVITY=Literal['adventure','investigation','horror','romance','combat','social','exploration','survival']
AI_FUNDED_GM={'ai_gm','all_ai_table','co_gm_ai_support','human_gm_ai_team'}
class PartyCreate(Named):
    requestId:str
    humanPlayers:int=Field(default=2,ge=1,le=6)
    settingGenre:SETTING_GENRES='fantasy'
    gmMode:GM_MODES='human_gm'
    aiPlayers:int=Field(default=0,ge=0,le=6)
    prepNotes:str=Field(default='',max_length=1500)
    openingStyle:Literal['standard','social','mission','journey','mystery','crisis','scenario']='standard'
    creationPath:CREATION_PATHS='rapide'
    characterProvisionMode:CHARACTER_PROVISION='biography_free'
    era:str=Field(default='',max_length=40)
    scenarioMode:Literal['generate','library']='generate'
    worldId:str=Field(default='',max_length=128)
    rulesetId:str=Field(default='',max_length=128)
    castId:str=Field(default='',max_length=128)
    scenarioId:str=Field(default='',max_length=128)
    selectionModes:dict[str,CHOICE_MODE]=Field(default_factory=dict)
    gameTypes:list[ACTIVITY]=Field(default_factory=lambda:['adventure'],min_length=1,max_length=8)
    startingLevel:int=Field(default=1,ge=1,le=10)
    characterAllocationMode:Literal['point_buy','random','fixed']='point_buy'
    ruleCustomization:dict|None=None
    seed:int|None=Field(default=None,ge=0,le=2147483647)
    campaignMode:Literal['autonomous_scenario','campaign']='autonomous_scenario'
    worldComplexity:Literal['','minimal','basic','medium','major','extended']=''
    sessionDurationMinutes:int|None=Field(default=None,ge=15,le=720)
    interactionMode:Literal['shared_text','seat_whispers']='shared_text'
    worldWorkshop:bool=False
    worldAssistance:Literal['procedural','ai']='ai'
    @model_validator(mode='after')
    def coherent_choices(self):
        for kind,mode in self.selectionModes.items():
            if kind not in {'world','ruleset','cast','scenario'} or (mode=='player_vote' and kind not in {'world','ruleset'}):
                raise ValueError('Catégorie de décision non prise en charge.')
            value=getattr(self,kind+'Id')
            if mode=='manager_choice' and not value:raise ValueError('Sélectionnez un pack.')
            if mode in {'random','player_vote'} and value:raise ValueError('Choix délégué incompatible avec un pack imposé.')
        if len(set(self.gameTypes))!=len(self.gameTypes):raise ValueError('Activités dupliquées.')
        if self.ruleCustomization is not None:
            if (self.creationPath!='avance' or self.worldWorkshop or not self.rulesetId
                    or self.selectionModes.get('ruleset')!='manager_choice'
                    or any(v=='player_vote' for v in self.selectionModes.values())):
                raise ValueError('Les règles personnalisées exigent un pack choisi en mode avancé, sans vote.')
            if len(json.dumps(self.ruleCustomization))>24000 or set(self.ruleCustomization)-{'characterOptions','characterCreation','modularResolution'}:
                raise ValueError('Personnalisation de règles non autorisée.')
        if self.scenarioId and self.scenarioMode!='library':raise ValueError('Scénario de bibliothèque requis.')
        if self.worldWorkshop and (self.aiPlayers or any(v=='player_vote' for v in self.selectionModes.values()) or self.worldId.startswith('user_worldv_')):
            raise ValueError('Un atelier ne comporte ni joueurs IA, ni vote, ni version déjà scellée.')
        return self
class WorldDraftRequest(Body):
    payload:dict=Field(default_factory=dict)
    previewId:str=Field(default='',max_length=64)
class WorldPublishRequest(Body):
    worldVersionId:str=Field(min_length=1,max_length=128)
class Command(Body):commandId:str=Field(min_length=8,max_length=80)
class Restore(Body):saveId:str;commandId:str=Field(default_factory=lambda:uuid.uuid4().hex,min_length=8,max_length=80)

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
    if (s.ROOT/'maintenance').exists() and req.url.path!='/healthz':
        return JSONResponse({'detail':'Mise à jour de la bêta en cours. Vos données sont conservées.'},status_code=503)
    if req.method not in ['GET','HEAD'] and (req.headers.get('origin')!=_public_base() or not req.headers.get('content-type','').startswith('application/json')):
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
    return {'user':s.public(u),'csrf':u['csrf'],'spaces':spaces,'version':os.environ.get('TALEVYR_APP_SHA','development'),'limits':['Bêta : contributions reçues durablement; résolution sérialisée, questions privées limitées aux connaissances. Canaux privés distants non qualifiés.','Sans délégation explicite : aucune IA réelle. Les ateliers enrichis ne sont pas ouverts.']}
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
    if (b.status is not None and b.status not in ['active','pending','suspended']) or (b.level is not None and b.level not in ['player','manager']):raise HTTPException(422,'Statut non disponible.')
    with s.db() as c:
        target=c.execute('SELECT * FROM users WHERE id=?',(ident,)).fetchone()
        if not target:raise HTTPException(404,'Compte introuvable.')
        status=b.status if b.status is not None else target['status'];level=b.level if b.level is not None else target['level']
        if status==target['status'] and level==target['level']:return {'updated':False}
        if target['super']:raise HTTPException(403,'Le propriétaire ne se suspend pas par ce parcours.')
        if target['status']=='activation' and status=='active' and not target['pwh']:raise HTTPException(409,'Le destinataire doit choisir son mot de passe par activation.')
        c.execute('UPDATE users SET status=?,level=? WHERE id=?',(status,level,ident))
        if status!=target['status'] and status!='active':c.execute('UPDATE sessions SET revoked=1 WHERE user=?',(ident,));c.execute('UPDATE codes SET revoked=1 WHERE target=?',(ident,))
        s.event(c,u['id'],'account_authority_changed',payload={'target':ident,'status':status,'level':level})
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
        members=[dict(x) for x in c.execute("SELECT u.id,u.name,m.role,m.active,coalesce(ms.status,CASE WHEN m.active THEN 'active' ELSE 'revoked' END) AS authorityState FROM memberships m JOIN users u ON u.id=m.user LEFT JOIN membership_state ms ON ms.space=m.space AND ms.user=m.user WHERE m.space=?",(space,))] if manager else []
    return {'space':dict(p),'role':m['role'],'parties':parties,'members':members,'funding':'Données synthétiques; voir le financement et les coûts effectifs de chaque partie.' if p['synthetic'] else 'Aucune clé globale. Le financement se règle explicitement par partie.'}
@app.put('/api/beta/spaces/{space}/members')
def update_member(space:str,b:Member,req:Request):
    u=user(req)
    if b.role not in ['organizer','player']:raise HTTPException(422,'Rôle non disponible.')
    with s.db() as c:
        s.membership(c,u,space,True);owner=c.execute('SELECT owner FROM spaces WHERE id=?',(space,)).fetchone()['owner']
        if b.user==owner:raise HTTPException(403,'Le propriétaire reste membre de son espace.')
        target=c.execute('SELECT * FROM users WHERE id=?',(b.user,)).fetchone()
        if not target or target['status']!='active':raise HTTPException(403,'Compte globalement validé requis.')
        old=c.execute('SELECT * FROM memberships WHERE space=? AND user=?',(space,b.user)).fetchone()
        transition=b.transition or ('grant' if b.active else 'revoke')
        if transition not in ['grant','suspend','resume','revoke']:raise HTTPException(422,'Transition non disponible.')
        if transition in ['suspend','resume'] and not old:raise HTTPException(409,'Aucune appartenance à suspendre ou reprendre.')
        if transition=='grant' and old and not old['active']:
            state=c.execute('SELECT status FROM membership_state WHERE space=? AND user=?',(space,b.user)).fetchone()
            if state and state[0]=='suspended':raise HTTPException(409,'Suspension en cours : reprendre explicitement ou révoquer avant une nouvelle attribution.')
        if transition=='resume':
            state=c.execute('SELECT status FROM membership_state WHERE space=? AND user=?',(space,b.user)).fetchone()
            if not state or state[0]!='suspended':raise HTTPException(409,'Une révocation exige une nouvelle attribution explicite.')
        role=old['role'] if transition in ['suspend','resume'] else b.role
        enabled=transition in ['grant','resume']
        c.execute('INSERT INTO memberships VALUES (?,?,?,?) ON CONFLICT(space,user) DO UPDATE SET role=excluded.role,active=excluded.active',(space,b.user,role,int(enabled)))
        c.execute('INSERT INTO membership_state VALUES (?,?,?) ON CONFLICT(space,user) DO UPDATE SET status=excluded.status',(space,b.user,'active' if enabled else ('suspended' if transition=='suspend' else 'revoked')))
        if transition=='revoke' or (transition=='grant' and old and not old['active']):
            c.execute('UPDATE gm SET active=0 WHERE user=? AND party IN (SELECT id FROM parties WHERE space=?)',(b.user,space))
            c.execute('UPDATE participants SET active=0 WHERE user=? AND party IN (SELECT id FROM parties WHERE space=?)',(b.user,space))
        s.event(c,u['id'],'membership_changed',space,payload={'target':b.user,'active':enabled,'role':role,'transition':transition})
    return {'updated':True}

def backend(space,path,method='GET',body=None,headers=None,context=None):
    # Space ids originate in the control DB; no path/host/command supplied by the browser.
    uuid.UUID(space);root=s.SPACES_ROOT/space
    with s.db() as db:
        state=db.execute('SELECT status FROM spaces WHERE id=?',(space,)).fetchone()
    if not state or state['status']!='ready':raise HTTPException(503,'Espace en préparation, maintenance ou indisponible.')
    token=(root/'bridge').read_text().strip()
    if context and context.get('party') and path.startswith('/api/play/sessions/'):
        context={**context,'policy':json.dumps(finance.policies(context['party']),separators=(',',':'))}
    with httpx.Client(transport=httpx.HTTPTransport(uds=str(root/'run/engine.sock')),base_url='http://engine',timeout=600 if path.endswith('/preparation/tick') or path=='/__beta/finance-configure' else 90) as c:
        return c.request(method,path,json=body,headers={'X-Beta-Bridge':token,**(headers or {}),**{'X-Beta-'+k:v for k,v in (context or {}).items()}})
def checked(r):
    if r.status_code>=400:
        if r.status_code in [401,403,404,409,422]:raise HTTPException(r.status_code,r.json().get('detail','Opération refusée.'))
        raise HTTPException(503,'Le moteur est indisponible; aucune donnée abandonnée.')
    return r.json()
def call_party(p,suffix,method='GET',body=None,cap=None,headers=None,u=None):
    return backend(p['space'],'/api/play/sessions/'+p['native']+suffix,method,body,{'X-Table-Capability':cap or p['op'],**(headers or {})},{'account':u['id'] if u else '', 'space':p['space'],'party':p['id']})
def _provision_flags(mode:str):
    # biography_free / rules_explicit keep player agency; imposed/gm modes freeze sheet choice.
    imposed=mode in {'pregenerated_imposed','gm_curated'}
    return {
        'characterProvisionMode':{
            'biography_free':'player_selected',
            'rules_explicit':'player_selected',
            'ai_assisted':'player_selected',
            'pregenerated_optional':'pregenerated_optional',
            'pregenerated_imposed':'pregenerated_imposed',
            'gm_curated':'gm_curated',
        }.get(mode,'player_selected'),
        'imposedCharacters':imposed,
        'characterAuthorshipMode':'ai_assisted_background_only' if mode=='ai_assisted' else ('player_authored_only' if mode in {'biography_free','rules_explicit'} else 'ai_assisted_partial'),
        'rulesSheetRequired':mode=='rules_explicit',
    }
def _bootstrap_from_setup(setup:dict,join:str):
    workshop=bool(setup.get('worldWorkshop'))
    gm=('ai_gm' if setup.get('worldAssistance')=='ai' else 'human_gm') if workshop else setup.get('gmMode','human_gm')
    needs_ai=gm in AI_FUNDED_GM
    modes=setup.get('selectionModes') or {}
    provision=_provision_flags(setup.get('characterProvisionMode','biography_free'))
    cfg={
        'campaignName':setup['name'],
        'humanPlayers':1 if workshop else setup['humanPlayers'],
        'aiPlayers':int(setup.get('aiPlayers',0) or 0),
        'settingGenre':'' if setup.get('worldId') or modes.get('world') in {'random','player_vote'} else setup.get('settingGenre','fantasy'),
        'era':setup.get('era') or '',
        'scenarioMode':'generate' if workshop else ('library' if modes.get('scenario')=='random' else setup.get('scenarioMode','generate')),
        'language':setup.get('language','fr'),
        'gmMode':gm,
        'provider':'openai',
        'model':'' if needs_ai else 'gpt-6-luna',
        'baseUrl':'https://api.openai.com/v1',
        'stagedLaunch':True,
        'asyncPreparationSpeed':'slow' if setup.get('creationPath')!='rapide' else 'balanced',
        # Rich prep budget keeps scenario+cast+opening recoverable without silently
        # replacing provider work when a first opening frame needs one retry.
        'generationCostPolicy':{'profile':'rich' if (needs_ai or int(setup.get('aiPlayers',0) or 0)>0) else 'balanced',
                                **({'preGame':{'providerTasks':[]}} if not needs_ai else {})},
        'setupVoteCategories':[k for k,v in modes.items() if v=='player_vote'],
        'selectionModes':modes,
        'gameTypes':setup.get('gameTypes') or ['adventure'],
        'startingLevel':setup.get('startingLevel',1),
        'characterAllocationMode':setup.get('characterAllocationMode','point_buy'),
        'ruleCustomization':setup.get('ruleCustomization'),
        'campaignMode':setup.get('campaignMode','autonomous_scenario'),
        'worldWorkshop':workshop,
        'worldComplexity':setup.get('worldComplexity') or '',
        'sessionDurationMinutes':setup.get('sessionDurationMinutes'),
        'interactionMode':setup.get('interactionMode','shared_text'),
        'worldMemoryPolicy':'campaign_persistent' if setup.get('campaignMode')=='campaign' else 'session_ephemeral',
        'embeddingPlan':{'enabled':False},
        'managerCode':secrets.token_urlsafe(32),
        'joinCode':join,
        'seed':setup.get('seed') if setup.get('seed') is not None else time.time_ns()%10000000,
        'creationPath':setup.get('creationPath','rapide'),
        **provision,
    }
    cfg.update(prepNotes=setup.get('prepNotes',''),openingStyle=setup.get('openingStyle','standard'))
    for kind in ('world','ruleset','cast','scenario'):
        if setup.get(kind+'Id'):cfg[kind+'Id']=setup[kind+'Id']
    if workshop:
        cfg.update(aiPlayers=0,npcEnabled=False,setupVoteCategories=[],selectionModes={})
        for kind in ('ruleset','cast','scenario'):cfg.pop(kind+'Id',None)
        cfg['generationCostPolicy']['preGame']={'providerTasks':['world_foundry','creative_critique'] if needs_ai else []}
    return cfg
@app.post('/api/beta/spaces/{space}/parties')
def create_party(space:str,b:PartyCreate,req:Request):
    u=user(req)
    if b.aiPlayers and b.gmMode=='human_gm' and b.creationPath=='rapide':
        # Companions remain allowed; financement companion_director is checked at prepare.
        pass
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
            setup={**b.model_dump(),'language':json.loads(u['preferences']).get('language','fr')}
            if setup['seed'] is None:setup['seed']=secrets.randbelow(2147483647)
            setup['creationContract']=72
            c.execute('INSERT INTO party_setup VALUES (?,?)',(ident,json.dumps(setup)))
            s.event(c,u['id'],'party_creation_reserved',space,ident)
    # The UUID and request key are durable before sending to the engine. A lost
    # response is recovered by the engine's canonical betaContext, not a new game.
    with s.db() as c:
        setup=json.loads(c.execute('SELECT payload FROM party_setup WHERE party=?',(ident,)).fetchone()[0])
    cfg=_bootstrap_from_setup(setup,join)
    result=checked(backend(space,'/api/play/bootstrap','POST',cfg,context={'account':u['id'],'space':space,'party':ident}))
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');s.membership(c,u,space,True)
        c.execute("UPDATE parties SET native=?,op=?,status='preparation' WHERE id=? AND native=''",(result['sessionId'],result['operatorCapability']['token'],ident));c.execute('INSERT OR IGNORE INTO party_sources VALUES (?,?)',(ident,result['sessionId']));s.event(c,u['id'],'party_created',space,ident)
    return {'id':ident,'status':'preparation'}
def party_setup(party):
    with s.db() as c:row=c.execute('SELECT payload FROM party_setup WHERE party=?',(party,)).fetchone()
    return json.loads(row[0]) if row else {}

def author_access(u,space,party):
    p,_=s.party_access(u,space,party,organize=True)
    if party_setup(party).get('worldWorkshop'):
        if p['created_by']!=u['id']:raise HTTPException(403,'Atelier réservé à son auteur.')
    elif not _human_gm_authorized(u,party):
        raise HTTPException(403,'Habilitation MJ nécessaire pour consulter le canon.')
    return p

@app.get('/api/beta/spaces/{space}/catalog')
def creation_catalog(space:str,req:Request):
    u=user(req)
    with s.db() as c:s.membership(c,u,space,True)
    result=checked(backend(space,'/api/play/catalog'))
    return {k:[{f:r.get(f) for f in ('id','title','description','worldVersionId','publicationKind') if f in r} for r in result.get(k,[]) if isinstance(r,dict)] for k in ('worlds','rulesets','casts','scenarios')}

@app.get('/api/beta/spaces/{space}/world-studio/options')
def studio_options(space:str,req:Request):
    u=user(req)
    with s.db() as c:s.membership(c,u,space,True)
    return checked(backend(space,'/api/play/world-studio/options'))

@app.post('/api/beta/spaces/{space}/world-studio/preview')
def studio_preview(space:str,b:WorldDraftRequest,req:Request):
    u=user(req)
    with s.db() as c:s.membership(c,u,space,True)
    s.throttle('studio:'+u['id'],20,60)
    historical='historicalDossier' in b.payload
    if b.previewId or len(json.dumps(b.payload))>(128000 if historical else 16000):raise HTTPException(422,'Paramètres invalides.')
    allowed={'title','description','seed','genre','era','techLevel','magicLevel','tone','complexityLevel','horrorMode','secrecy','detailDepth','surpriseMode','coherenceBias','historicalDossier','physicalEnvironment'}
    if historical and not isinstance(b.payload['historicalDossier'],dict):raise HTTPException(422,'Dossier historique JSON invalide.')
    if set(b.payload)-allowed:raise HTTPException(422,'Paramètre non autorisé.')
    return checked(backend(space,'/__beta/world-preview','POST',{'payload':{**b.payload,'language':json.loads(u['preferences']).get('language','fr')}},context={'account':u['id'],'space':space}))

@app.post('/api/beta/spaces/{space}/world-studio/publish-draft')
def studio_draft_publish(space:str,b:WorldDraftRequest,req:Request):
    u=user(req)
    with s.db() as c:s.membership(c,u,space,True)
    if not b.previewId or b.payload:raise HTTPException(422,'Identifiant d’aperçu requis, sans nouvelle génération.')
    return checked(backend(space,'/__beta/world-draft-publish','POST',{'previewId':b.previewId},context={'account':u['id'],'space':space}))

@app.get('/api/beta/spaces/{space}/parties/{party}/world')
def studio_review(space:str,party:str,req:Request):
    u=user(req);p=author_access(u,space,party)
    result=checked(backend(space,'/__beta/world-review','POST',{'session':p['native']},context={'account':u['id'],'space':space,'party':party}))
    if author_access(u,space,party)['native']!=p['native']:raise HTTPException(409,'Branche remplacée.')
    return result

@app.post('/api/beta/spaces/{space}/parties/{party}/world/publish')
def studio_publish(space:str,party:str,b:WorldPublishRequest,req:Request):
    u=user(req);p=author_access(u,space,party);key=req.headers.get('X-Command-Id') or uuid.uuid4().hex
    with operation(u,p,key,'publish-world',b.model_dump(),organize=True) as op:
        if op.cached:return op.cached
        result=checked(backend(space,'/__beta/world-publish','POST',{'session':p['native'],'worldVersionId':b.worldVersionId},context={'account':u['id'],'space':space,'party':party}));op.ack=True
        author_access(u,space,party);op.finish(result)
    return result

@app.get('/api/beta/spaces/{space}/parties/{party}')
def party_detail(space:str,party:str,req:Request):
    u=user(req);p,m=s.party_access(u,space,party)
    with s.db() as c:
        organize=c.execute("SELECT 1 FROM memberships WHERE space=? AND user=? AND active=1 AND role IN ('owner','organizer')",(space,u['id'])).fetchone() is not None
        participants=[dict(x) for x in c.execute('SELECT u.id,u.name,m.active FROM participants m JOIN users u ON u.id=m.user WHERE m.party=?',(party,))] if organize else []
        saves=[dict(x) for x in c.execute('SELECT id,slot,created FROM saves WHERE party=? ORDER BY created DESC',(party,))]
    with s.db() as c:participation=c.execute('SELECT status FROM participant_state WHERE party=? AND user=?',(party,u['id'])).fetchone()
    return {'participationState':participation[0] if participation else 'ready','id':party,'name':p['name'],'status':p['status'],'organize':organize,'participant':bool(m) and not party_setup(party).get('worldWorkshop'),'participants':participants,'saves':saves,'worldWorkshop':bool(party_setup(party).get('worldWorkshop')),'canPublishWorld':organize and ((p['created_by']==u['id']) if party_setup(party).get('worldWorkshop') else _human_gm_authorized(u,party))}
@app.put('/api/beta/spaces/{space}/parties/{party}/participants')
def participants(space:str,party:str,b:Member,req:Request):
    u=user(req);p,_=s.party_access(u,space,party,organize=True)
    if party_setup(party).get('worldWorkshop'):raise HTTPException(409,'Un atelier ne reçoit pas de joueurs.')
    with s.db() as c:
        target=c.execute('SELECT * FROM users WHERE id=?',(b.user,)).fetchone()
        if not target:raise HTTPException(404,'Compte introuvable.')
        s.membership(c,dict(target),space)
        c.execute('INSERT INTO participants(party,user,active) VALUES (?,?,?) ON CONFLICT(party,user) DO UPDATE SET active=excluded.active',(party,b.user,int(b.active)));s.event(c,u['id'],'participation_changed',space,party,{'target':b.user,'active':b.active})
    return {'updated':True}
@app.post('/api/beta/spaces/{space}/parties/{party}/invitations')
def party_invitation(space:str,party:str,req:Request):
    u=user(req);s.party_access(u,space,party,organize=True)
    if party_setup(party).get('worldWorkshop'):raise HTTPException(409,'Un atelier ne reçoit pas de joueurs.')
    with s.db() as c:code=s.issue_code(c,'party',target=party,space=space);s.event(c,u['id'],'party_invite_created',space,party)
    return {'code':code}
class Redeem(Body):code:str=Field(max_length=128)
@app.post('/api/beta/redeem')
def redeem(b:Redeem,req:Request):
    u=user(req);s.active(u);s.throttle('redeem:'+u['id'])
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');r=s.consume(c,b.code,'party')
        old=c.execute('SELECT * FROM memberships WHERE space=? AND user=?',(r['space'],u['id'])).fetchone()
        state=c.execute('SELECT status FROM membership_state WHERE space=? AND user=?',(r['space'],u['id'])).fetchone()
        if state and state[0]=='suspended':raise HTTPException(409,'Appartenance suspendue : reprise explicite par le gestionnaire requise.')
        role=old['role'] if old and old['active'] else 'player'
        if old and not old['active']:
            c.execute('UPDATE gm SET active=0 WHERE user=? AND party IN (SELECT id FROM parties WHERE space=?)',(u['id'],r['space']))
            c.execute('UPDATE participants SET active=0 WHERE user=? AND party IN (SELECT id FROM parties WHERE space=?)',(u['id'],r['space']))
        c.execute('INSERT INTO memberships VALUES (?,?,?,1) ON CONFLICT(space,user) DO UPDATE SET role=excluded.role,active=1',(r['space'],u['id'],role))
        c.execute("INSERT INTO membership_state VALUES (?,?,'active') ON CONFLICT(space,user) DO UPDATE SET status='active'",(r['space'],u['id']))
        c.execute('INSERT INTO participants(party,user) VALUES (?,?) ON CONFLICT(party,user) DO UPDATE SET active=1',(r['target'],u['id']));s.event(c,u['id'],'party_invite_redeemed',r['space'],r['target'])
    return {'space':r['space'],'party':r['target']}
def configure_financed(p,u,key):
    with s.db() as cp:
        row=cp.execute('SELECT payload FROM party_setup WHERE party=?',(p['id'],)).fetchone()
    setup=json.loads(row[0]) if row else {}
    workshop=bool(setup.get('worldWorkshop'))
    gm=('ai_gm' if setup.get('worldAssistance')=='ai' else 'human_gm') if workshop else setup.get('gmMode','human_gm')
    ai_players=0 if workshop else int(setup.get('aiPlayers',0) or 0)
    if gm not in AI_FUNDED_GM and ai_players<=0:return
    policies=finance.policies(p['id'])
    required=['world_foundry','creative_critique','scenario_plan','npc_and_cast','opening_frame','gm_presenter'] if gm in AI_FUNDED_GM else []
    if workshop:required=['world_foundry','creative_critique']
    elif setup.get('worldId','').startswith('user_worldv_'):required=[r for r in required if r not in {'world_foundry','creative_critique'}]
    if ai_players>0:required.append('companion_director')
    missing=[r for r in required if r not in policies]
    if missing:raise HTTPException(409,'Sans financement : autorisez et sélectionnez '+', '.join(missing)+'.')
    checked(backend(p['space'],'/__beta/finance-configure','POST',{'session':p['native'],'gmMode':gm if gm in AI_FUNDED_GM else 'human_gm','policy':policies,'command':key},context={'account':u['id'],'space':p['space'],'party':p['id']}))

@app.post('/api/beta/spaces/{space}/parties/{party}/prepare')
def prepare(space:str,party:str,req:Request):
    u=user(req);p,_=s.party_access(u,space,party,organize=True)
    key=req.headers.get('X-Command-Id') or uuid.uuid4().hex
    if party_setup(party).get('worldWorkshop'):author_access(u,space,party)
    with operation(u,p,key,'prepare',{},organize=True) as op:
        if op.cached:return op.cached
        current=checked(call_party(p,'',u=u))['state']
        if current['lobby']['phase'] in {'world_vote','rules_vote'}:raise HTTPException(409,'Terminez les votes avant la préparation.')
        if current.get('asyncPreparation',{}).get('status')!='done':configure_financed(p,u,key)
        result=checked(call_party(p,'/preparation/tick','POST',{'executeReady':True},headers={'X-Command-Id':key},u=u));op.ack=True
        progress=result.get('asyncPreparation',{});safe={k:progress.get(k) for k in ['status','percent','doneCount','totalCount','failedCount','runningLabels','nextQueuedLabels','failedLabels','guidance']};safe['operationId']=key
        phase=checked(call_party(p,'',u=u))['state']['lobby']['phase']
        status=p['status'] if p['status'] in ['pause','recruitment'] else ('playable' if phase=='in_play' else 'preparation')
        def finalize(c):
            c.execute('UPDATE parties SET status=? WHERE id=?',(status,party));s.event(c,u['id'],'preparation_requested',space,party)
        op.finish(safe,finalize)
    return safe

@app.post('/api/beta/spaces/{space}/parties/{party}/launch')
def launch(space:str,party:str,req:Request):
    u=user(req);p,_=s.party_access(u,space,party,organize=True);key=req.headers.get('X-Command-Id') or uuid.uuid4().hex
    if party_setup(party).get('worldWorkshop'):raise HTTPException(409,'Un atelier doit être publié, pas ouvert comme partie.')
    with operation(u,p,key,'launch',{},organize=True) as op:
        if op.cached:return op.cached
        current=checked(call_party(p,'',u=u))
        if current['state']['lobby']['phase'] in {'world_vote','rules_vote'}:raise HTTPException(409,'Votes non terminés.')
        if current['state'].get('asyncPreparation',{}).get('status')!='done':raise HTTPException(409,'Préparation inachevée ou à reprendre après modification des fiches. Utilisez « Préparer la partie » avant de l’ouvrir.')
        checked(call_party(p,'/lobby/advance','POST',{'phase':'in_play','managerCode':current['state']['lobby']['managerCode']},u=u));op.ack=True
        def finalize(c):
            c.execute("UPDATE parties SET status='playable' WHERE id=?",(party,));s.event(c,u['id'],'party_opened',space,party)
        result={'status':'playable','operationId':key};op.finish(result,finalize)
    return result

class PartyState(Body):status:str
@app.patch('/api/beta/spaces/{space}/parties/{party}/status')
def party_status(space:str,party:str,b:PartyState,req:Request):
    u=user(req);p,_=s.party_access(u,space,party,organize=True)
    if b.status not in ['pause','recruitment']:raise HTTPException(422,'Utilisez le lancement pour ouvrir la partie.')
    with operation(u,p,req.headers.get('X-Command-Id') or uuid.uuid4().hex,'party-status',{'status':b.status},organize=True) as op:
        def finalize(c):
            c.execute('UPDATE parties SET status=? WHERE id=?',(b.status,party));s.event(c,u['id'],'party_status_changed',space,party,{'status':b.status})
        result={'status':b.status};op.finish(result,finalize)
    return result

def player_context(u,space,party,expected_native=None):
    p,m=s.party_access(u,space,party,play=True)
    if party_setup(party).get('worldWorkshop'):raise HTTPException(409,'Un atelier ne reçoit pas de joueurs.')
    if expected_native is not None and p['native']!=expected_native:raise HTTPException(409,'Branche remplacée; rechargez votre partie.')
    with s.db() as c:
        waiting=c.execute('SELECT status FROM participant_state WHERE party=? AND user=?',(party,u['id'])).fetchone()
    if waiting and waiting[0]=='awaiting_assignment':raise HTTPException(409,'Votre personnage n’est pas attesté dans cette sauvegarde. Réassociation explicite requise auprès du gestionnaire; aucun autre personnage attribué.')
    if m['cap']:return p,m
    key='join:'+u['id']+':'+p['native']
    with operation(u,p,key,'join',{'user':u['id']},play=True) as op:
        if op.cached:return p,op.cached
        if m['seat']:
            result=checked(backend(space,'/__beta/capability','POST',{'session':p['native'],'seat':m['seat'],'actor':m['actor'],'account':u['id']}));seat=m['seat'];actor=m['actor'];cap=result['token']
        else:
            result=checked(call_party(p,'/lobby/join','POST',{'seatName':u['name'],'password':p['join_code']},u=u));seat=result['joinedSeatId'];actor=result['joinedActorId'];cap=result['playerCapability']['token']
        op.ack=True;value={'seat':seat,'actor':actor,'cap':cap}
        def finalize(c):c.execute('UPDATE participants SET seat=?,actor=?,cap=? WHERE party=? AND user=?',(seat,actor,cap,party,u['id']))
        op.finish(value,finalize)
    return p,value

def guarded_engine_call(u,p,suffix,method,body,cap,headers,organize,gm=False):
    key=headers.get('X-Command-Id') or uuid.uuid4().hex
    safe=suffix.split('?')[0] in {'/action','/roll','/roll-request','/arbitrate-intent','/reaction','/advance-ai','/conversation/continue','/turn/skip','/clarification/vote-skip','/table/free-roll-share','/character/ability','/ai-cost-sharing'}
    with operation(u,p,key,'engine:'+suffix.split('?')[0],{'body':body,'path':suffix},organize=organize,play=not (organize or gm),replay_safe=safe,gm=gm) as op:
        if op.cached is not None:return op.cached
        with s.db() as c:current=op.check(c)
        if current['status'] in ['pause','recruitment']:raise HTTPException(409,'Partie en pause ou recrutement.')
        result=checked(call_party(p,suffix,method,body,cap=cap,headers={**headers,'X-Command-Id':key},u=u));op.ack=True
        def finalize(c):
            if suffix=='/ai-cost-sharing':
                c.execute('INSERT INTO party_policy VALUES (?,?) ON CONFLICT(party) DO UPDATE SET cost_sharing=excluded.cost_sharing',(p['id'],int(result.get('sharingEnabled',False))))
                s.event(c,u['id'],'cost_sharing_changed',p['space'],p['id'],{'enabled':bool(result.get('sharingEnabled',False))})
        op.finish(result,finalize)
        return result
PLAYER_GET={'/view','/sync','/lobby','/memory','/memory/search','/canonical-consequences','/turn/stream'}
PLAYER_POST={'/action','/roll','/roll-request','/arbitrate-intent','/reaction','/advance-ai','/conversation/continue','/turn/skip','/clarification/vote-skip','/table/free-roll-share','/lobby/bio','/lobby/bio/propose','/lobby/vote','/lobby/ready','/lobby/chat','/lobby/character/preview','/lobby/character/save','/round/question','/round/share','/round/yield','/character/ability'}
GM_GET={'/gm-assist','/gm-regie'}

def _gm_path_allowed(method:str,suffix:str)->bool:
    if method=='GET' and suffix in GM_GET:return True
    if method=='POST' and (suffix=='/gm-assist/generate' or suffix=='/gm-assist/npc/create' or (suffix.startswith('/gm-assist/proposals/') and suffix.endswith('/accept'))):
        return True
    if method=='PATCH' and suffix.startswith('/gm-assist/proposals/'):return True
    return False

def _human_gm_authorized(u,party)->bool:
    with s.db() as c:
        prow=c.execute('SELECT space FROM parties WHERE id=?',(party,)).fetchone()
        if not prow:return False
        try:s.require_party_gm(c,u,prow[0],party)
        except HTTPException:return False
        return True

@app.api_route('/api/beta/spaces/{space}/parties/{party}/engine/{path:path}',methods=['GET','POST','PATCH','DELETE'])
async def proxy(space:str,party:str,path:str,req:Request):
    u=user(req)
    # A granted MJ can operate the narrative cockpit without being a participant
    # or organizer. Other paths retain the normal party-access boundary.
    with s.db() as c:
        row=c.execute('SELECT native FROM parties WHERE id=? AND space=?',(party,space)).fetchone()
    gm_prefix='api/play/sessions/'+row['native'] if row else ''
    gm_entry=bool(gm_prefix and path.startswith(gm_prefix+'/') and _gm_path_allowed(req.method,path[len(gm_prefix):]))
    p,_=s.gm_party_access(u,space,party) if gm_entry else s.party_access(u,space,party)
    if any(x in ('.','..') for x in path.split('/')) or '\\' in path or '%' in path:raise HTTPException(403,'Chemin non autorisé.')
    if path=='api/play/catalog' and req.method=='GET':return checked(backend(space,'/api/play/catalog'))
    prefix='api/play/sessions/'+p['native'];suffix=path[len(prefix):] if path.startswith(prefix+'/') else ''
    if path.startswith('api/play/sessions/') and not suffix:
        requested=path.split('/')[3]
        with s.db() as c:old=c.execute('SELECT 1 FROM party_sources WHERE party=? AND native=?',(party,requested)).fetchone()
        if old and requested!=p['native']:raise HTTPException(409,'Cette branche a été remplacée. Rechargez la partie; aucune commande redirigée.')
    cost=bool(re.fullmatch(r'/ai-costs/(?:overview|roles|models|journal|export\.json|attempts/[a-f0-9]{32})',suffix)) or suffix=='/ai-cost-sharing'
    gm_cockpit=_gm_path_allowed(req.method,suffix)
    organization=False
    m=None
    if cost:
        try:s.party_access(u,space,party,organize=True);organization=True
        except HTTPException:pass
        if req.method=='PATCH' and (suffix!='/ai-cost-sharing' or not organization):raise HTTPException(403,'Organisation requise.')
        if req.method not in ['GET','PATCH']:raise HTTPException(403,'Opération non exposée.')
    elif gm_cockpit:
        if not _human_gm_authorized(u,party):
            raise HTTPException(403,'Cockpit MJ réservé au MJ habilité.')
    elif not ((req.method=='GET' and suffix in PLAYER_GET) or (req.method=='POST' and suffix in PLAYER_POST)):
        raise HTTPException(403,'Cette fonction ne fait pas partie de votre espace de jeu.')
    if cost and not organization:
        with s.db() as c:policy=c.execute('SELECT cost_sharing FROM party_policy WHERE party=?',(party,)).fetchone()
        if not policy or not policy[0]:raise HTTPException(403,'Le partage des coûts est désactivé.')
    if not organization and not gm_cockpit:
        if cost:p,m=s.party_access(u,space,party,play=True)
        else:p,m=await run_in_threadpool(player_context,u,space,party,p['native'])
    elif gm_cockpit:
        # Prefer the party operator capability (full regie); refresh if missing.
        p,_=s.gm_party_access(u,space,party)
        if not p.get('op'):
            op=checked(backend(space,'/__beta/operator','POST',{'session':p['native']}))
            with s.db() as c:c.execute('UPDATE parties SET op=? WHERE id=?',(op['token'],party));p['op']=op['token']
        m={'seat':'','actor':'','cap':p['op']}
    if suffix=='/turn/stream' and req.method=='GET':
        return await relay_stream(req,u,p,m)
    if req.method!='GET' and p['status'] in ['pause','recruitment']:raise HTTPException(409,'Partie en pause ou recrutement; aucune conséquence engagée.')
    body=await req.json() if req.method!='GET' else None
    if suffix=='/lobby/bio/propose' and 'companion_director' not in finance.policies(party):raise HTTPException(409,'Financez le rôle compagnon pour proposer une biographie.')
    if isinstance(body,dict) and not gm_cockpit:
        if body.get('actorId') and (not m or body['actorId']!=m['actor']):raise HTTPException(403,'Autre personnage interdit.')
        if body.get('seatId') and (not m or body['seatId']!=m['seat']):raise HTTPException(403,'Autre siège interdit.')
    query=dict(req.query_params)
    if query.get('actorId') and (not m or query['actorId']!=m['actor']) and not gm_cockpit:raise HTTPException(403,'Autre personnage interdit.')
    if query.get('seatId') and (not m or query['seatId']!=m['seat']) and not gm_cockpit:raise HTTPException(403,'Autre siège interdit.')
    if suffix=='/view':query.update(actorId=m['actor'],seatId=m['seat'])
    # Player reads stay on view:player with their bound actor; never grant view:canonical.
    if suffix=='/canonical-consequences' and not gm_cockpit and m and m.get('actor'):
        query.update(actorId=m['actor'])
    headers={k:req.headers[k] for k in ['X-Command-Id','X-Expected-Revision'] if k in req.headers}
    from urllib.parse import urlencode
    if req.method!='GET':await run_in_threadpool(s.throttle,'game-write:'+u['id'],60,60)
    if cost and req.method=='GET':
        with s.db() as c:
            sources=[row[0] for row in c.execute('SELECT native FROM party_sources WHERE party=?',(party,))]
        data=checked(await run_in_threadpool(backend,space,'/__beta/costs','POST',{'session':p['native'],'sources':list(set(sources+[p['native']])),'filters':{},'manage':organization,'attempt':None}))
        from branch_demo.ai_costs import merge_projection
        try:data=merge_projection(data,finance.spend(party=party)['rows'],query)
        except (ValueError,OverflowError):raise HTTPException(422,'Filtres de coûts invalides.')
        fresh,_=s.party_access(u,space,party,organize=organization,play=not organization)
        if fresh['native']!=p['native']:raise HTTPException(409,'Branche remplacée : rechargez les coûts.')
        if not organization:
            with s.db() as cp:sharing=cp.execute('SELECT cost_sharing FROM party_policy WHERE party=?',(party,)).fetchone()
            if not sharing or not sharing[0]:raise HTTPException(403,'Le partage des coûts a été retiré.')
        if '/attempts/' in suffix:
            data=next((r for r in data['rows'] if r['attempt_id']==suffix.split('/')[-1]),None)
            if data is None:raise HTTPException(404,'Tentative introuvable.')
    else:
        target=suffix+('?' + urlencode(query) if query else '')
        cap=p['op'] if (organization or gm_cockpit) else m['cap']
        if req.method!='GET':data=await run_in_threadpool(guarded_engine_call,u,p,target,req.method,body,cap,headers,organization,gm_cockpit)
        else:
            response=await run_in_threadpool(call_party,p,target,req.method,body,cap=cap,headers=headers,u=u);data=checked(response)
            latest,_=s.gm_party_access(u,space,party) if gm_cockpit else s.party_access(u,space,party,play=not organization,organize=organization)
            if latest['native']!=p['native']:raise HTTPException(409,'Réponse d’une ancienne branche écartée. Rechargez la partie.')
            if suffix=='/view':
                from beta.contributions import cache_view
                await run_in_threadpool(cache_view,u,p,m,data)
    if cost:
        if req.method=='GET' and 'sharingEnabled' in data:
            with s.db() as c:policy=c.execute('SELECT cost_sharing FROM party_policy WHERE party=?',(party,)).fetchone()
            data['sharingEnabled']=bool(policy and policy[0])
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
                    current=s.identity(req.cookies.get(COOKIE,''));latest,_=s.party_access(current,p['space'],p['id'],play=True)
                    if latest['native']!=p['native']:raise HTTPException(409,'Flux d’une ancienne branche.')
                except HTTPException:
                    yield b'event: error\ndata: {"detail":"Acces revoque"}\n\n';return
                yield chunk
        finally:await response.aclose();await client.aclose()
    return StreamingResponse(chunks(),media_type='text/event-stream')

@app.post('/api/beta/spaces/{space}/parties/{party}/save')
def save(space:str,party:str,b:Command,req:Request):
    u=user(req);p,m=s.party_access(u,space,party,play=True);ident=str(uuid.uuid5(uuid.NAMESPACE_URL,party+':'+b.commandId))
    with operation(u,p,b.commandId,'save',{},play=True) as op:
        if op.cached:return op.cached
        with s.db() as c:
            old=c.execute('SELECT * FROM saves WHERE id=?',(ident,)).fetchone()
            if old:
                result={'id':ident,'slot':old['slot']};op.finish(result);return result
        if not op.plan:
            current=checked(call_party(p,'',u=u));rev=current['authority']['revision']
            with s.db() as c:bindings=[dict(row) for row in c.execute("SELECT user,seat,actor FROM participants WHERE party=? AND seat!='' AND active=1",(party,))]
            op.prepare({'revision':rev,'slot':'beta-'+ident,'bindings':bindings})
        slot=op.plan['slot'];result=checked(call_party(p,'/save','POST',{'slotName':slot},headers={'X-Command-Id':b.commandId,'X-Expected-Revision':str(op.plan['revision'])},u=u));op.ack=True
        def finalize(c):
            c.execute('INSERT INTO saves VALUES (?,?,?,?,?)',(ident,party,result['sessionId'],slot,time.time()))
            c.execute('INSERT OR IGNORE INTO party_sources VALUES (?,?)',(party,p['native']))
            c.executemany('INSERT INTO save_bindings VALUES (?,?,?,?)',[(ident,x['user'],x['seat'],x['actor']) for x in op.plan['bindings']])
            s.event(c,u['id'],'game_saved',space,party)
        receipt={'id':ident,'slot':slot};op.finish(receipt,finalize)
    return receipt
@app.post('/api/beta/spaces/{space}/parties/{party}/restore')
def restore(space:str,party:str,b:Restore,req:Request):
    u=user(req);p,_=s.party_access(u,space,party,organize=True)
    with operation(u,p,b.commandId,'restore',{'saveId':b.saveId},organize=True) as op:
        if op.cached:return op.cached
        if not op.plan:
            with s.db() as c:saved=c.execute('SELECT * FROM saves WHERE id=? AND party=?',(b.saveId,party)).fetchone()
            if not saved:raise HTTPException(404,'Sauvegarde introuvable.')
            op.prepare({'slot':saved['slot'],'checkpoint':saved['native']})
        result=checked(call_party(p,'/load-slot','POST',{'slotName':op.plan['slot'],'sessionId':op.plan['checkpoint'],'resumeKey':b.commandId},u=u));op.ack=True
        oldop=checked(backend(space,'/__beta/operator','POST',{'session':result['sessionId']}))
        def finalize(c):
            c.executemany('INSERT OR IGNORE INTO party_sources VALUES (?,?)',[(party,p['native']),(party,result['sessionId'])])
            c.execute('UPDATE parties SET native=?,op=? WHERE id=?',(result['sessionId'],oldop['token'],party))
            bindings={row['user']:row for row in c.execute('SELECT * FROM save_bindings WHERE save=?',(b.saveId,))}
            rows=c.execute('SELECT user FROM participants WHERE party=?',(party,)).fetchall();receipt['waitingParticipantCount']=sum(row['user'] not in bindings for row in rows)
            for participant in rows:
                binding=bindings.get(participant['user']);status='ready' if binding else 'awaiting_assignment'
                c.execute("UPDATE participants SET seat=?,actor=?,cap='' WHERE party=? AND user=?",(binding['seat'] if binding else '',binding['actor'] if binding else '',party,participant['user']))
                c.execute('INSERT INTO participant_state VALUES (?,?,?) ON CONFLICT(party,user) DO UPDATE SET status=excluded.status',(party,participant['user'],status))
            s.event(c,u['id'],'fiction_restored',space,party,{'source':op.plan['checkpoint'],'native':result['sessionId']})
        receipt={'restored':True,'native':result['sessionId'],'checkpointNotice':result.get('checkpointNotice'),'participants':'Les personnages absents du point sauvegardé restent en attente de réassociation.'};op.finish(receipt,finalize)
    return receipt
@app.get('/api/beta/spaces/{space}/parties/{party}/operations')
def operation_status(space:str,party:str,req:Request):
    u=user(req);s.party_access(u,space,party)
    with s.db() as c:return {'operations':[dict(row) for row in c.execute('SELECT command,kind,native,status,error FROM party_operations WHERE party=? AND user=? ORDER BY rowid DESC LIMIT 30',(party,u['id']))]}
class GM(Body):user:str;active:bool=True
@app.put('/api/beta/admin/parties/{party}/gm')
def grant_gm(party:str,b:GM,req:Request):
    u=admin(req)
    with s.db() as c:
        p=c.execute('SELECT space FROM parties WHERE id=?',(party,)).fetchone();target=c.execute('SELECT * FROM users WHERE id=?',(b.user,)).fetchone()
        if not p or not target:raise HTTPException(404,'Partie ou compte introuvable.')
        if b.active:s.membership(c,dict(target),p['space'])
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
    data=checked(backend(space,'/__beta/audit/'+p['native']))
    with s.db() as c:
        fresh=s.current(c,u)
        if not fresh['super']:
            s.membership(c,u,space)
            if not c.execute('SELECT 1 FROM gm WHERE party=? AND user=? AND active=1',(party,u['id'])).fetchone():raise HTTPException(403,'Habilitation MJ retirée.')
        latest=c.execute('SELECT native FROM parties WHERE id=?',(party,)).fetchone()[0]
        if latest!=p['native']:raise HTTPException(409,'Audit de branche antérieure; sélectionner explicitement cet historique.')
    return data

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
        p,m=s.party_access(u,space,party,play=True)
        with s.db() as c:policy=c.execute('SELECT cost_sharing FROM party_policy WHERE party=?',(party,)).fetchone()
        if not policy or not policy[0]:return HTMLResponse('<html lang="fr"><h1>Partage des coûts désactivé</h1><p>Le gestionnaire peut autoriser cette consultation.</p><a href="/">Retour au portail</a></html>',status_code=403)
    page=(CODE_ROOT/'branch_demo_static/ai-costs.html').read_text()
    page=page.replace("'?session='+encodeURIComponent(s.campaign)+'&view='+view", "'?space="+space+"&party="+party+"&view='+view")
    context={'space':space,'party':party,'native':p['native'],'seat':m['seat'],'actor':m['actor'],'costs':True,'synthetic':bool(space_detail(space,req)['space']['synthetic'])}
    script=(CODE_ROOT/'beta/game_bridge.js').read_text().replace('/*CONTEXT*/',json.dumps(context).replace('<','\\u003c'))
    return HTMLResponse(page.replace('<script>','<script>'+script+'</script><script>',1))

from beta import finance
import sys
finance.install(sys.modules[__name__])

from beta import regie_portal
regie_portal.install(sys.modules[__name__])

from beta import contributions
contributions.install(__import__(__name__,fromlist=['app']))
