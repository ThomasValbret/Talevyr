"""Opt-in operator diagnostics. Never a source of fictional context.

Snapshots are content addressed; final transport requests are captured separately
from engine proposals. A missing capture is never reconstructed from live state.
"""
from contextvars import ContextVar
from contextlib import contextmanager
from functools import wraps
import hashlib, html, json, math, os, re, sqlite3, time, uuid
from datetime import datetime, timezone
from pathlib import Path

CURRENT = ContextVar('talevyr_regie', default={})
CONNECTION_ALIAS = ContextVar('talevyr_connection_alias', default='Connexion non capturée')
SECRET_KEYS = {'secret','password','pwh','cookie','set-cookie','csrf','invitation','activationcode','recoverycode','passwordhash','token','admintoken','managercode','joincode','managercopyline','playercopyline','hostcode','playercode','apikey','apikeyenv','authorization','x-table-capability','playercapability','operatorcapability'}
PREPARATION_PHASES = ('scenario_plan','npc_and_cast','opening_frame','world_foundry','creative_critique')
PHASES = (*PREPARATION_PHASES,'gm_presenter','npc_director','companion_director','rules_arbiter')

def enabled(): return bool(os.environ.get('TALEVYR_REGIE_DB'))
def utc(): return datetime.now(timezone.utc).isoformat()
def clean(value):
    if isinstance(value, dict):
        result = {}
        for key, child in value.items():
            name = key.lower()
            actor_secret = name == 'secret' and str(value.get('type') or '') in {'npc', 'human', 'ai'} and value.get('id')
            sensitive = (name in SECRET_KEYS and not actor_secret) or name.endswith('token') or name.endswith('urlwithcode') or name == 'copyline'
            if sensitive:
                result[key] = '[expurgé]'
            elif name in {'error', 'error_text', 'errortext'} and isinstance(child, str):
                result[key] = clean_technical_error(child)
            else:
                result[key] = clean(child)
        return result
    if isinstance(value, (list, tuple)):
        return [clean(child) for child in value]
    if isinstance(value, str):
        # Preserve the historical key/Bearer filter. Opaque access-label scrubbing
        # belongs to technical errors, not arbitrary fictional prose/passwords.
        value=_ERROR_ACCESS_FIELDS.sub(lambda m: m.group(1)+'[expurgé]' if re.search(r'(?i)authorization|x-beta-bridge|x-table-capability|x-api-key',m.group(1)) else m.group(0),value)
        return re.sub(r'(?i)sk-(?:proj-)?[A-Za-z0-9_-]{12,}|Bearer\s+\S+', '[expurgé]', value)
    return value


# Exception messages can contain serialized HTTP headers or connection settings.
# Scrub only technical access fields; narrative actor secrets remain diagnostic data.
_ERROR_ACCESS_FIELDS = re.compile(
    r"(?i)(\b(?:authorization|proxy-authorization|x-table-capability|x-beta-bridge|x-admin-token|x-api-key|api[_-]?key|password|passwordhash|access[_-]?token|refresh[_-]?token|session[_-]?token|csrf|managercode|joincode|activationcode|recoverycode|invitationcode|client[_-]?secret|(?-i:[A-Z][A-Z0-9_]*_(?:API_KEY|ACCESS_TOKEN|WRITE_TOKEN|AUTH_TOKEN|PASSWORD)))\b[\"']?\s*[:=]\s*)"
    r"(?:\[expurgé\]|\"[^\"\r\n]*\"|'[^'\r\n]*'|(?:Bearer|Basic)\s+[^\s,;}\]]+|[^\s,;}\]]+)"
)
_ERROR_COOKIE_HEADERS = re.compile(
    r"(?i)(\b(?:cookie|set-cookie)\b[\"']?\s*[:=]\s*)(?:\[expurgé\]|\"[^\"\r\n]*\"|'[^'\r\n]*'|[^\r\n}]+)"
)

def _scrub_access_text(text):
    text = _ERROR_COOKIE_HEADERS.sub(lambda m: m.group(1)+'[expurgé]', text)
    text = _ERROR_ACCESS_FIELDS.sub(lambda m: m.group(1)+'[expurgé]', text)
    # URL userinfo is a transport credential, not fictional prose.
    text = re.sub(r'(https?://)[^/\s:@]+:[^/\s@]+@', r'\1[expurgé]@', text)
    return re.sub(r'(?i)sk-(?:proj-)?[A-Za-z0-9_-]{12,}|Bearer\s+\S+', '[expurgé]', text)

def clean_technical_error(error):
    return _scrub_access_text(str(error))

def db(path=None):
    path=Path(path or os.environ['TALEVYR_REGIE_DB']);path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    c=sqlite3.connect(path,timeout=30);c.row_factory=sqlite3.Row
    c.execute('PRAGMA temp_store=MEMORY')
    c.executescript('''CREATE TABLE IF NOT EXISTS snapshots(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS steps(id TEXT PRIMARY KEY,run TEXT,sid TEXT,kind TEXT,started TEXT,ended TEXT,before_id TEXT,after_id TEXT,payload TEXT);
    CREATE TABLE IF NOT EXISTS attempts(id TEXT PRIMARY KEY,run TEXT,step TEXT,sid TEXT,phase TEXT,status TEXT,bound REAL,cost REAL,started TEXT,ended TEXT,payload TEXT,cancelled INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS annotations(id TEXT PRIMARY KEY,step TEXT,created TEXT,payload TEXT);
    CREATE TABLE IF NOT EXISTS connection_aliases(reference_hash TEXT PRIMARY KEY, alias TEXT UNIQUE);
    CREATE INDEX IF NOT EXISTS regie_steps_started ON steps(started);
    CREATE INDEX IF NOT EXISTS regie_attempts_started ON attempts(started);''')
    return c

def identify_connection(provider, reference):
    if not enabled():return
    # Hash the configuration reference, NEVER the credential value or its prefix.
    key=hashlib.sha256((provider+':'+reference).encode()).hexdigest()
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        row=c.execute('SELECT alias FROM connection_aliases WHERE reference_hash=?',(key,)).fetchone()
        alias=row[0] if row else 'API '+str(c.execute('SELECT count(*) FROM connection_aliases').fetchone()[0]+1)
        if not row:c.execute('INSERT INTO connection_aliases VALUES (?,?)',(key,alias))
    CONNECTION_ALIAS.set(alias)

def put_snapshot(c,value):
    payload=json.dumps(clean(value),ensure_ascii=False,sort_keys=True);key=hashlib.sha256(payload.encode()).hexdigest()
    c.execute('INSERT OR IGNORE INTO snapshots VALUES (?,?)',(key,payload));return key

def capture_validation(*, kind, decision, reason, proposal, context=None):
    """Attach a validator decision to the current diagnostic request, not fiction.

    In particular a rejected preview survives an engine state rollback. Accepted
    previews are deliberately not described as committed consequences.
    """
    rows=CURRENT.get().get('validations')
    if not enabled() or not isinstance(rows,list):return
    rows.append(clean({'kind':kind,'decision':decision,'reason':clean_technical_error(reason),
                       'proposal':proposal,'context':context,'at':utc()}))

def state(sid):
    if not sid:return None
    path=os.environ.get('DB_PATH')
    if not path or not Path(path).exists():return None
    with sqlite3.connect('file:'+path+'?mode=ro',uri=True) as c:
        row=c.execute('SELECT workspace_state,revision FROM sessions WHERE id=?',(sid,)).fetchone()
    return {'revision':row[1],'state':json.loads(row[0])} if row else None

def policy(phase, source=None):
    prep=phase in PREPARATION_PHASES
    base={'method':'staged_provider_v1' if prep else 'on_demand_v1','version':1,'model':'gpt-6-luna','serviceTier':'flex','fallbacks':[],
          'reasoningEffort':'none','maxOutputTokens':4096 if prep else 1200,'requestTimeoutSeconds':180 if prep else 90,
          'acceptedWaitSeconds':None,'onDeadline':'hold','maxAttempts':1,'preparedElements':'enrich_existing_validated','structure':'existing_engine_contract'}
    base.update((source or {}).get(phase,{}) if isinstance(source,dict) else {})
    # gpt-5-nano rejects reasoning_effort=none; use cheapest supported effort.
    if str(base.get('model') or '').startswith('gpt-5') and base.get('reasoningEffort') in (None,'none',''):
        base['reasoningEffort']='minimal'
    if base['method']!=('staged_provider_v1' if prep else 'on_demand_v1'):raise ValueError('Méthode non disponible pour cette phase')
    ALLOWED_MODELS=('gpt-6-luna','gpt-5-nano','gpt-5.4-nano')
    if base['model'] not in ALLOWED_MODELS or base['serviceTier'] not in ('flex','default'):raise ValueError('Modèle ou niveau non autorisé')
    if base['version']!=1 or base['preparedElements']!='enrich_existing_validated' or base['structure']!='existing_engine_contract':raise ValueError('Contrat de génération non disponible')
    if base['fallbacks']:raise ValueError('Secours automatiques non disponibles pour cette tranche')
    if base['reasoningEffort'] not in ('none','minimal','low','medium'):raise ValueError('Effort non disponible')
    if not 64<=int(base['maxOutputTokens'])<=8192:raise ValueError('Plafond de sortie invalide')
    if not 1<=float(base['requestTimeoutSeconds'])<=1800:raise ValueError('Timeout technique invalide')
    if base['acceptedWaitSeconds'] is not None and (not math.isfinite(float(base['acceptedWaitSeconds'])) or float(base['acceptedWaitSeconds'])<=0):raise ValueError('Attente invalide')
    if base['onDeadline']!='hold' or int(base['maxAttempts'])!=1:raise ValueError('Seule une tentative par envoi, échéance en attente sans application automatique')
    return base

def wait_state(started, p, now):
    if p.get('acceptedWaitSeconds') is None:return 'sans échéance produit'
    return 'attente acceptée' if now-started<float(p['acceptedWaitSeconds']) else 'échéance dépassée — résultat à examiner'

def dependencies(s):
    s=(s or {}).get('state') or {}
    return {'selected':(s.get('lobby') or {}).get('selected'),'biographies':[(a.get('id'),a.get('biography')) for a in (s.get('actors') or {}).get('humans',[])],
            'scene':s.get('scene'),'phases':((s.get('config') or {}).get('generationCostPolicy') or {}).get('phases')}

def signature(s):return hashlib.sha256(json.dumps(dependencies(s),sort_keys=True).encode()).hexdigest()

def phase_call(fn):
    @wraps(fn)
    def wrapped(*args,**kwargs):
        s=kwargs.get('state') or (args[0] if args else {})
        phase=kwargs.get('task_id') or kwargs.get('role') or 'gm_presenter'
        if not enabled() and not ((s.get('config') or {}).get('generationCostPolicy') or {}).get('phases'):return fn(*args,**kwargs)
        prior=CURRENT.get();sid=s.get('sessionId') or prior.get('sid','')
        source=((s.get('config') or {}).get('generationCostPolicy') or {}).get('phases') or {}
        source={**source,**((prior.get('beta') or {}).get('policy') or {})}
        p=policy(phase,source)
        ctx={**prior,'sid':sid,'phase':phase,'policy':p,'dependencies':signature(state(sid)) if enabled() else None}
        own_step=not bool(ctx.get('step'))
        ctx['workId']=uuid.uuid5(uuid.NAMESPACE_URL,sid+':'+phase+':'+str(ctx['dependencies'] or '')).hex
        if not ctx.get('step'):
            recovery=str(((s.get('providerRecovery') or {}).get('events') or [{}])[-1].get('at') or '')
            ctx['step']=uuid.uuid5(uuid.NAMESPACE_URL,ctx['workId']+':'+recovery).hex
        token=CURRENT.set(ctx)
        started=utc()
        if own_step and enabled():
            with db() as c:
                snap=put_snapshot(c,state(sid));c.execute('INSERT OR IGNORE INTO steps VALUES (?,?,?,?,?,?,?,?,?)',(ctx['step'],os.environ.get('TALEVYR_REGIE_RUN','regie'),sid,'provider:'+phase,started,None,snap,snap,json.dumps({'phase':phase,'policy':p})))
        try:return fn(*args,**kwargs)
        finally:
            if own_step and enabled():
                with db() as c:c.execute('UPDATE steps SET ended=?,after_id=? WHERE id=?',(utc(),put_snapshot(c,state(sid)),ctx['step']))
            CURRENT.reset(token)
    return wrapped

def begin_attempt(payload, url, timeout):
    if enabled() and os.environ.get('TALEVYR_INFERENCE_PAUSED')=='1':
        from branch_demo.providers import ProviderCallError
        raise ProviderCallError('Recette terminée : les inférences sont suspendues, historique consultable.')
    configured=CURRENT.get().get('policy')
    if configured and (payload.get('model','').startswith('gpt-6') or payload.get('model','').startswith('gpt-5')):
        payload.update(service_tier=configured['serviceTier'],reasoning_effort=configured['reasoningEffort'])
        payload['max_completion_tokens']=min(int(payload.get('max_completion_tokens') or configured['maxOutputTokens']),int(configured['maxOutputTokens']))
        timeout=float(configured['requestTimeoutSeconds'])
    if not enabled():return None,timeout
    if url!='https://api.openai.com/v1/chat/completions' or payload.get('model') not in ('gpt-6-luna','gpt-5-nano','gpt-5.4-nano'):raise RuntimeError('Envoi bloqué : transport/modèle hors périmètre de recette')
    ctx=CURRENT.get();p=ctx.get('policy') or policy('gm_presenter')
    payload.update(service_tier=p['serviceTier'],reasoning_effort=p['reasoningEffort'])
    payload['max_completion_tokens']=min(int(payload.get('max_completion_tokens') or p['maxOutputTokens']),int(p['maxOutputTokens']))
    if payload.get('stream'):payload['stream_options']={'include_usage':True}
    # UTF-8 bytes bound token count conservatively, with message overhead margin.
    # Reserve Standard with the highest documented 12h cache-write input price.
    bound=(len(json.dumps(payload,ensure_ascii=False).encode())+4096)*.25/1e6+payload['max_completion_tokens']*.50/1e6+0.000001
    row={'connectionAlias':CONNECTION_ALIAS.get(),'request':clean(payload),'url':url,'timeoutSeconds':p['requestTimeoutSeconds'],'policy':p,'context':ctx,'applicationSha':os.environ.get('TALEVYR_APP_SHA','non capturé'),
         'currency':'USD','provider':'openai','pricingDate':'2026-11-16','ratesStandardUSDPerMillion':{'input':.10,'cacheRead':.01,'cacheWrite30m':.125,'cacheWrite12h':.25,'output':.50},
         'dependencySignature':ctx.get('dependencies'),'usage':None,'response':None}
    attempt=uuid.uuid4().hex;run=os.environ.get('TALEVYR_REGIE_RUN','regie')
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        used=c.execute('SELECT count(*),coalesce(sum(coalesce(cost,bound)),0) FROM attempts').fetchone()
        limit=min(1.,float(os.environ.get('TALEVYR_BUDGET_USD','1')));cap=min(80,int(os.environ.get('TALEVYR_ATTEMPT_LIMIT','80')))
        if used[0]>=cap or used[1]+bound>limit:raise RuntimeError('Budget global de recette épuisé : aucun envoi')
        if ctx.get('step') and c.execute('SELECT 1 FROM attempts WHERE step=? AND cancelled=1',(ctx['step'],)).fetchone():raise RuntimeError('Travail annulé : reprise explicite nécessaire')
        c.execute('INSERT INTO attempts(id,run,step,sid,phase,status,bound,started,payload) VALUES (?,?,?,?,?,?,?,?,?)',
                  (attempt,run,ctx.get('step'),ctx.get('sid'),ctx.get('phase','probe'),'reserved',bound,utc(),json.dumps(row,ensure_ascii=False)))
    return attempt,float(p['requestTimeoutSeconds'])

def p_wait_expired(p, started):
    return p.get('acceptedWaitSeconds') is not None and (datetime.fromisoformat(utc())-datetime.fromisoformat(started)).total_seconds() > float(p['acceptedWaitSeconds'])

def finish_attempt(attempt, response=None, error=None):
    if not attempt:return
    with db() as c:
        row=c.execute('SELECT * FROM attempts WHERE id=?',(attempt,)).fetchone();v=json.loads(row['payload']);v['response']=clean(response);v['error']=clean_technical_error(error) if error else None;v['errorType']=type(error).__name__ if error else None
        usage=(response or {}).get('usage');cost=None
        if isinstance(usage,dict) and 'prompt_tokens' in usage and 'completion_tokens' in usage:
            detail=usage.get('prompt_tokens_details') or {};cached=int(detail.get('cached_tokens') or 0);total=int(usage['prompt_tokens']);out=int(usage['completion_tokens'])
            # Effective returned tier; unknown cache duration retains the 12h upper rate.
            flex=(response or {}).get('service_tier')=='flex'
            ordinary_rate,read_rate,write_rate,out_rate=(.05,.005,.125,.25) if flex else (.10,.01,.25,.50)
            writes=detail.get('cache_write_tokens')
            if writes is None:
                cost=(max(0,total-cached)*write_rate+cached*read_rate+out*out_rate)/1e6
            else:
                writes=int(writes);cost=(max(0,total-cached-writes)*ordinary_rate+cached*read_rate+writes*write_rate+out*out_rate)/1e6
            v['usageBreakdown']={'ordinaryInput':max(0,total-cached-int(writes or 0)) if writes is not None else 'non capturé','cacheRead':cached,'cacheWrite':writes if writes is not None else 'non capturé','cacheWriteDuration':'non capturé' if writes else 'sans écriture rapportée','outputTotal':out,'reasoningSubset':(usage.get('completion_tokens_details') or {}).get('reasoning_tokens','non capturé')}
            v['pricingApplied']='Flex' if flex else 'Standard upper bound'
            v['ratesAppliedUSDPerMillion']={'input':ordinary_rate,'cacheRead':read_rate,'cacheWrite30m':.0625 if flex else .125,'cacheWrite12h':write_rate,'output':out_rate}
            v.update(usage=usage,estimatedUpperUSD=cost,cacheWriteDuration='non rapportée' if 'cache_write_tokens' not in detail else 'voir usage brut',servedModel=response.get('model','non capturé'),servedTier=response.get('service_tier','non capturé'))
        status='completed' if response is not None else 'uncertain'
        expired = p_wait_expired(v['policy'], row['started'])
        incompatible=bool(v.get('dependencySignature') and v['dependencySignature']!=signature(state(row['sid'])))
        reject=bool(row['cancelled']) or incompatible or expired
        if reject:status='not_applied';v['applicationRejection']='annulation' if row['cancelled'] else ('échéance produit dépassée, validation explicite nécessaire' if expired else 'contexte pertinent modifié')
        c.execute('UPDATE attempts SET status=?,cost=?,ended=?,payload=? WHERE id=?',(status,cost,utc(),json.dumps(clean(v),ensure_ascii=False),attempt))
    if reject:raise RuntimeError('Réponse conservée sans application : '+v['applicationRejection'])

def capture_http(app):
    return CaptureMiddleware(app)

class CaptureMiddleware:
    def __init__(self,app):self.app=app
    async def __call__(self,scope,receive,send):
        if not enabled() or scope['type']!='http' or not scope['path'].startswith('/api/play/') or '/regie' in scope['path'] or scope['path'].startswith(('/api/play/settings/','/api/play/admin/')):
            return await self.app(scope,receive,send)
        parts=scope['path'].split('/');sid=parts[4] if len(parts)>4 and parts[3]=='sessions' else ''
        # Only actionable requests and final player projections; no streaming fragments.
        tracked=scope['method'] in ('POST','PATCH') or scope['path'].endswith('/view')
        if not tracked:return await self.app(scope,receive,send)
        headers=dict(scope['headers']);step=uuid.uuid4().hex;before=state(sid);token=CURRENT.set({'sid':sid,'step':step,'command':headers.get(b'x-command-id',b'').decode(),'path':scope['path'],'acceptedAt':utc(),'beta':scope.get('state',{}).get('beta_context'),'validations':[]})
        body=[];result=[];status=0;started=utc()
        async def received():
            event=await receive()
            if event['type']=='http.request':body.append(event.get('body',b''))
            return event
        async def sent(event):
            nonlocal status
            if event['type']=='http.response.start':status=event['status']
            elif event['type']=='http.response.body' and sum(map(len,result))<4_000_000:result.append(event.get('body',b''))
            await send(event)
        try:await self.app(scope,received,sent)
        finally:
            def decode(chunks):
                try:return json.loads(b''.join(chunks))
                except Exception:return 'non capturé (flux ou réponse non JSON)'
            response_value=decode(result)
            if not sid and isinstance(response_value,dict):sid=str(response_value.get('sessionId') or '')
            if scope['path']=='/api/play/bootstrap' and status==200 and sid:
                from branch_demo.ai_costs import attach_dedicated
                attach_dedicated(os.environ.get('TALEVYR_REGIE_RUN','regie'),sid)
            payload={'beta':scope.get('state',{}).get('beta_context'),'request':clean(decode(body)),'response':clean(decode(result)),'status':status,'path':scope['path'],'query':{k:v for k,v in __import__('urllib.parse',fromlist=['parse_qs']).parse_qs(scope.get('query_string',b'').decode()).items() if k in {'actorId','seatId'}},'command':CURRENT.get().get('command'),'validations':CURRENT.get().get('validations',[]),'applicationSha':os.environ.get('TALEVYR_APP_SHA','non capturé')}
            with db() as c:
                c.execute('INSERT INTO steps VALUES (?,?,?,?,?,?,?,?,?)',(step,os.environ.get('TALEVYR_REGIE_RUN','regie'),sid,scope['method'],started,utc(),put_snapshot(c,before),put_snapshot(c,state(sid)),json.dumps(payload,ensure_ascii=False)))
            CURRENT.reset(token)

def checkpoint(state_value, task_id):
    if not enabled():return
    sid=state_value.get('sessionId','');step=uuid.uuid4().hex
    with db() as c:
        snap=put_snapshot(c,{'state':state_value});c.execute('INSERT INTO steps VALUES (?,?,?,?,?,?,?,?,?)',(step,os.environ.get('TALEVYR_REGIE_RUN','regie'),sid,'checkpoint:'+task_id,utc(),utc(),snap,snap,json.dumps({'checkpoint':task_id,'applicationSha':os.environ.get('TALEVYR_APP_SHA','non capturé')})))

def bundle(sid='',run='',*,compact=False,step=''):
    if not enabled():
        return {'available':False,'reason':'Capture non activée',**({'captureMode':'selected_instant_v1','steps':[],'attempts':[],'snapshots':{},'annotations':[]} if compact else {})}
    if compact:return selected_bundle(sid,run,step)
    with db() as c:
        steps=[dict(x) for x in c.execute('SELECT * FROM steps WHERE (?="" OR sid=?) AND (?="" OR run=?) ORDER BY started',(sid,sid,run,run))]
        attempts=[dict(x) for x in c.execute('SELECT * FROM attempts WHERE (?="" OR sid=?) AND (?="" OR run=?) ORDER BY started',(sid,sid,run,run))]
        ids={x['id'] for x in steps};annotations=[dict(x) for x in c.execute('SELECT * FROM annotations ORDER BY created') if x['step'] in ids]
        snapshots={key:json.loads(c.execute('SELECT payload FROM snapshots WHERE id=?',(key,)).fetchone()[0]) for x in steps for key in (x['before_id'],x['after_id'])}
    for x in steps+attempts+annotations:x['payload']=json.loads(x['payload'])
    return clean({'available':True,'steps':steps,'attempts':attempts,'snapshots':snapshots,'annotations':annotations,'budget':budget(),'truth':'Données capturées; observation navigateur à consulter séparément. Aucun raisonnement interne du modèle.'})


def selected_bundle(sid,run='',step=''):
    """Read an index plus one captured instant; never decode the whole archive.

    SQL extracts only small provenance fields for navigation. Payload/snapshot
    decoding happens after selection, including deduplication of before/after.
    A missing native step may be an authoritative financial-only capture, which
    the portal joins without fabricating a fictional snapshot.
    """
    with db() as c:
        where='WHERE sid=? AND (?="" OR run=?)'
        columns='id,run,sid,kind,started,ended,before_id,after_id'
        provenance="json_object('path',json_extract(payload,'$.path'),'checkpoint',json_extract(payload,'$.checkpoint'),'command',json_extract(payload,'$.command'),'applicationSha',json_extract(payload,'$.applicationSha'),'attemptId',json_extract(payload,'$.attemptId'))"
        rows=c.execute('SELECT '+columns+",CASE WHEN json_valid(payload) THEN "+provenance+" ELSE '{}' END AS payload FROM steps "+where+' ORDER BY started,id',(sid,run,run))
        steps=[{**dict(r),'payload':json.loads(r['payload']),'captureLoaded':False} for r in rows]
        selected=next((r for r in steps if r['id']==step),None) if step else (steps[-1] if steps else None)
        snapshots={};annotations=[];attempts=[]
        if selected:
            selected['payload']=json.loads(c.execute('SELECT payload FROM steps WHERE id=? AND sid=?',(selected['id'],sid)).fetchone()[0]);selected['captureLoaded']=True
            for key in {selected['before_id'],selected['after_id']}-{None,''}:
                row=c.execute('SELECT payload FROM snapshots WHERE id=?',(key,)).fetchone()
                if row:snapshots[key]=json.loads(row[0])
            annotations=[{**dict(r),'payload':json.loads(r['payload'])} for r in c.execute('SELECT * FROM annotations WHERE step=? ORDER BY created',(selected['id'],))]
        reference=(selected or {}).get('payload',{}).get('attemptId') or ''
        for row in c.execute('SELECT id,run,step,sid,phase,status,bound,cost,started,ended FROM attempts '+where+' ORDER BY started,id',(sid,run,run)):
            item={**dict(row),'payload':{},'captureLoaded':False}
            if selected and (item['step']==selected['id'] or item['id']==reference):
                item['payload']=json.loads(c.execute('SELECT payload FROM attempts WHERE id=?',(item['id'],)).fetchone()[0]);item['captureLoaded']=True
            attempts.append(item)
        runs=[r[0] for r in c.execute('SELECT DISTINCT run FROM steps WHERE sid=? ORDER BY run',(sid,)) if r[0]]
    return clean({'available':True,'captureMode':'selected_instant_v1','selectedStep':selected['id'] if selected else '',
                  'steps':steps,'attempts':attempts,'snapshots':snapshots,'annotations':annotations,'runs':runs,
                  'truth':'Index historique et un seul instant chargé; aucune reconstruction depuis le présent.'})

def budget():
    with db() as c:
        r=c.execute('SELECT count(*),coalesce(sum(cost),0),coalesce(sum(CASE WHEN cost IS NULL THEN bound ELSE 0 END),0) FROM attempts').fetchone()
    return {'attempts':r[0],'estimatedUpperUSD':r[1],'outstandingReservationsUSD':r[2],'limitUSD':min(1.,float(os.environ.get('TALEVYR_BUDGET_USD','1'))),'attemptLimit':min(80,int(os.environ.get('TALEVYR_ATTEMPT_LIMIT','80'))),'invoiceKnown':False,'inferencesPaused':os.environ.get('TALEVYR_INFERENCE_PAUSED')=='1'}
