"""Party-scoped finance. The existing regie attempts table is the sole ledger.
Integer nano-USD, no transaction spans provider I/O. Secrets are separate files.
"""
import json,os,time,uuid,hashlib,secrets
from decimal import Decimal,ROUND_CEILING,InvalidOperation
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime,timezone
from fastapi import HTTPException,Request
from fastapi.responses import FileResponse
from beta import store as s
from branch_demo import regie
ROLES=list(regie.PHASES)
CATALOG={'roles':ROLES,'models':['gpt-6-luna','gpt-5-nano','gpt-5.4-nano'],'modes':['flex','default'],'currency':'USD','pricingDate':'2026-11-16','methods':['staged_provider_v1','on_demand_v1']}
# Published OpenAI short-context rates (USD/M). Local ledger uses high-bound input when cache-write class is undistinguished.
MODEL_RATES={
 'gpt-6-luna':{'flex':{'in':125,'cache':5,'out':250,'label_in':0.05,'label_out':0.25},'default':{'in':250,'cache':10,'out':500,'label_in':0.10,'label_out':0.50}},
 'gpt-5-nano':{'flex':{'in':25,'cache':3,'out':200,'label_in':0.025,'label_out':0.20},'default':{'in':50,'cache':5,'out':400,'label_in':0.05,'label_out':0.40}},
 # gpt-5.4-nano is listed for completeness but costs MORE than luna flex — prefer gpt-5-nano when saving.
 'gpt-5.4-nano':{'flex':{'in':100,'cache':10,'out':625,'label_in':0.10,'label_out':0.625},'default':{'in':200,'cache':20,'out':1250,'label_in':0.20,'label_out':1.25}},
}

def path():return s.ROOT/'finance.sqlite'
def money(v):
    try:d=Decimal(str(v))
    except InvalidOperation:raise HTTPException(422,'Montant USD invalide.')
    if not d.is_finite() or d<=0 or d>100:raise HTTPException(422,'Plafond bêta : supérieur à zéro, au plus 100 USD.')
    return int((d*10**9).to_integral_value(rounding=ROUND_CEILING))
def usd(v):return str(Decimal(int(v or 0))/10**9)
@contextmanager
def db():
    c=regie.db(path())
    try:
        c.executescript('''CREATE TABLE IF NOT EXISTS credentials(id TEXT PRIMARY KEY,owner TEXT,space TEXT,alias TEXT,provider TEXT,state TEXT,revision INTEGER,ceiling INTEGER);
        CREATE TABLE IF NOT EXISTS grants(id TEXT PRIMARY KEY,owner TEXT,credential TEXT,space TEXT,party TEXT,roles TEXT,models TEXT,modes TEXT,ceiling INTEGER,starts REAL,expires REAL,state TEXT,revision INTEGER,request_id TEXT,UNIQUE(owner,request_id));
        CREATE TABLE IF NOT EXISTS selections(party TEXT,role TEXT,grant_id TEXT,model TEXT,mode TEXT,PRIMARY KEY(party,role));
        CREATE TABLE IF NOT EXISTS share_pools(party TEXT,role TEXT,grant_id TEXT,model TEXT,mode TEXT,weight INTEGER,cursor INTEGER DEFAULT 0,PRIMARY KEY(party,role,grant_id));
        CREATE TABLE IF NOT EXISTS financial_context(attempt TEXT PRIMARY KEY,owner TEXT,credential TEXT,grant_id TEXT,grant_revision INTEGER,space TEXT,party TEXT,native TEXT,account TEXT,command TEXT,phase TEXT,request_hash TEXT,bound_nusd INTEGER,cost_nusd INTEGER,context TEXT,request_key TEXT UNIQUE,application TEXT DEFAULT 'pending');''')
        yield c;c.commit()
    except BaseException:c.rollback();raise
    finally:c.close()
def secret_path(ident):
    if not __import__('re').fullmatch('[a-f0-9-]{36}',ident):raise HTTPException(422,'Connexion invalide.')
    return s.ROOT/'finance-secrets'/ident
def write_secret(ident,value):
    if not isinstance(value,str) or not 8<=len(value)<=4096 or any(c.isspace() for c in value):raise HTTPException(422,'Clé invalide.')
    p=secret_path(ident);p.parent.mkdir(mode=0o700,exist_ok=True)
    temp=p.with_name('.'+uuid.uuid4().hex)
    fd=os.open(temp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'w') as f:f.write(value);f.flush();os.fsync(f.fileno())
    os.replace(temp,p)
    # A replaced secret invalidates any previous probe; deposit ≠ authentication.
    probe_path(ident).unlink(missing_ok=True)
def probe_path(ident):
    if not __import__('re').fullmatch('[a-f0-9-]{36}',ident):raise HTTPException(422,'Connexion invalide.')
    return s.ROOT/'finance-probes'/ident
def read_probe(ident):
    p=probe_path(ident)
    if not p.exists():return {'verificationStatus':'untested','verificationLabel':'Connexion non testée','checkedAt':None,'detail':'Le dépôt d’une clé ne prouve pas l’authentification.'}
    try:data=json.loads(p.read_text())
    except Exception:return {'verificationStatus':'untested','verificationLabel':'Connexion non testée','checkedAt':None,'detail':'Résultat de vérification illisible; relancez le test.'}
    status=str(data.get('verificationStatus') or 'untested')
    labels={
        'untested':'Connexion non testée',
        'verified':'Authentification vérifiée',
        'auth_refused':'Authentification refusée',
        'model_unavailable':'Modèle inaccessible',
        'rate_limited':'Limite de débit',
        'quota_exhausted':'Quota insuffisant',
        'unavailable':'Fournisseur indisponible',
        'format_invalid':'Format de clé refusé localement',
    }
    return {'verificationStatus':status,'verificationLabel':labels.get(status,status),'checkedAt':data.get('checkedAt'),'detail':data.get('detail') or '','modelsVisible':bool(data.get('modelsVisible'))}
def write_probe(ident,payload):
    p=probe_path(ident);p.parent.mkdir(mode=0o700,exist_ok=True)
    temp=p.with_name('.'+uuid.uuid4().hex)
    fd=os.open(temp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'w') as f:f.write(json.dumps(payload,ensure_ascii=False));f.flush();os.fsync(f.fileno())
    os.replace(temp,p)
    # Keep probes readable by the portal service account when written as root in recipes.
    try:
        st=p.parent.stat();os.chown(p,st.st_uid,st.st_gid)
    except OSError:
        pass
def public_credential(r):
    d=dict(r);d['ceilingUsd']=usd(d.pop('ceiling'))
    # state=active means deposited and eligible for grants — never "authenticated".
    d['depositState']=d.get('state')
    d.update(read_probe(d['id']))
    if d.get('state')=='active' and d['verificationStatus']=='untested':
        d['authorizationTruth']='Déposée, non authentifiée'
    elif d.get('state')=='active' and d['verificationStatus']=='verified':
        d['authorizationTruth']='Déposée et authentifiée — délégation distincte toujours requise'
    elif d.get('state')=='active':
        d['authorizationTruth']='Déposée — '+d['verificationLabel']
    else:
        d['authorizationTruth']=d.get('state') or 'inconnue'
    return d
def public_grant(r):
    d=dict(r)
    for k in ['roles','models','modes']:d[k]=json.loads(d[k])
    d['ceilingUsd']=usd(d.pop('ceiling'));d['expiresAt']=datetime.fromtimestamp(d['expires'],timezone.utc).isoformat() if d['expires'] else None;return d

def cp_authority(c,ctx):
    # Attached CP read inside an admission transaction; CP writer lock acquired too.
    p=c.execute('SELECT * FROM cp.parties WHERE id=? AND space=?',(ctx['party'],ctx['space'])).fetchone()
    if not p or p['native']!=ctx['sid']:raise HTTPException(409,'Branche remplacée : aucun nouvel envoi.')
    def member(uid):
        u=c.execute("SELECT * FROM cp.users WHERE id=? AND status='active'",(uid,)).fetchone()
        m=c.execute('SELECT * FROM cp.memberships WHERE user=? AND space=? AND active=1',(uid,ctx['space'])).fetchone()
        if not u or not m:raise HTTPException(403,'Compte ou appartenance retirés.')
        return u,m
    u,m=member(ctx['account'])
    participant=c.execute('SELECT 1 FROM cp.participants WHERE user=? AND party=? AND active=1',(ctx['account'],ctx['party'])).fetchone()
    narrative_grant=c.execute('SELECT 1 FROM cp.gm WHERE party=? AND user=? AND active=1',(ctx['party'],ctx['account'])).fetchone()
    if not participant and not narrative_grant and m['role'] not in ['owner','organizer']:raise HTTPException(403,'Participation retirée.')
    if m['role']=='owner' and u['level']!='manager':raise HTTPException(403,'Habilitation retirée.')
    return p,member
@contextmanager
def admission_db():
    # One attached connection locks both databases: no self-deadlock and no
    # authority change between the last check and durable admission.
    with db() as c:
        c.execute('ATTACH DATABASE ? AS cp',(str(s.ROOT/'control.sqlite'),))
        c.execute('BEGIN IMMEDIATE');yield c

def _pick_shared_financing_locked(c, party, role):
    """Share-pool picker that runs inside an open admission transaction."""
    rows=[dict(r) for r in c.execute(
        "SELECT p.party,p.role,p.grant_id,p.model,p.mode,p.weight,p.cursor,g.owner FROM share_pools p JOIN grants g ON g.id=p.grant_id WHERE p.party=? AND p.role=? AND g.state='active' ORDER BY p.grant_id",(party,role))]
    if not rows:return None
    eligible=[]
    for row in rows:
        remaining=_grant_remaining(c,row['grant_id'])
        if remaining<=0:continue
        eligible.append({**row,'remainingNusd':remaining})
    if not eligible:
        return {'exhausted':True,'role':role,'message':'Tous les financements partagés pour cette fonction sont épuisés.'}
    total_weight=sum(max(1,int(r.get('weight') or 1)) for r in eligible)
    cursor=int(rows[0].get('cursor') or 0)%max(1,total_weight)
    walk=0
    chosen=eligible[0]
    for row in eligible:
        walk+=max(1,int(row.get('weight') or 1))
        if cursor<walk:
            chosen=row
            break
    c.execute('UPDATE share_pools SET cursor=? WHERE party=? AND role=?',(int(rows[0].get('cursor') or 0)+1,party,role))
    return {'role':role,'grantId':chosen['grant_id'],'model':chosen['model'],'serviceTier':chosen['mode'],'owner':chosen['owner'],'remainingNusd':chosen['remainingNusd'],'policy':'share_pool_v1'}


def validate(c,ctx,payload,grant_id=None):
    if set(ctx).issuperset({'space','party','sid','account','command','phase'}) is False or not ctx['command']:raise HTTPException(422,'Contexte de commande non capturé.')
    if ctx['phase'] not in ROLES:raise HTTPException(403,'Fonction moteur non autorisée.')
    p,member=cp_authority(c,ctx)
    recovery=str(ctx.get('capacityRecovery') or '')=='1'
    recovery_grant=str(ctx.get('recoveryGrantId') or '').strip()
    if recovery and not grant_id and not recovery_grant:
        # Capacity recovery must bind the failed attempt's grant; never re-pick the pool.
        raise HTTPException(403,'Reprise capacité sans délégation d’origine.')
    bind_grant=grant_id or (recovery_grant if recovery else None)
    if bind_grant:
        # Engage/recheck or capacity recovery: never rotate the share pool; bind the same grant.
        g=c.execute('SELECT * FROM grants WHERE id=?',(bind_grant,)).fetchone()
        if recovery and not grant_id:
            if not g:raise HTTPException(403,'Délégation de reprise introuvable.')
            modes=json.loads(g['modes'] or '[]')
            req_mode=payload.get('service_tier','default')
            if req_mode!='default' or 'default' not in modes:
                raise HTTPException(403,'Reprise Standard non autorisée pour cette délégation.')
            # Keep the originally selected model; only the tier may change for capacity recovery.
    else:
        shared=_pick_shared_financing_locked(c,ctx['party'],ctx['phase'])
        if isinstance(shared,dict) and shared.get('exhausted'):
            raise HTTPException(409,str(shared.get('message') or 'Financement partagé épuisé.'))
        if isinstance(shared,dict) and shared.get('grantId'):
            if payload.get('model')!=shared['model'] or payload.get('service_tier','default')!=shared['serviceTier']:
                # Align the wire payload to the consented shared financier before reservation.
                payload['model']=shared['model']
                payload['service_tier']=shared['serviceTier']
            g=c.execute('SELECT * FROM grants WHERE id=?',(shared['grantId'],)).fetchone()
        else:
            sel=c.execute('SELECT grant_id,model,mode FROM selections WHERE party=? AND role=?',(ctx['party'],ctx['phase'])).fetchone()
            if not sel:raise HTTPException(409,'Sans financement : choisissez explicitement une délégation pour cette fonction.')
            req_mode=payload.get('service_tier','default')
            if payload.get('model')!=sel['model']:
                raise HTTPException(403,'Politique sélectionnée incompatible.')
            if req_mode!=sel['mode']:
                raise HTTPException(403,'Politique sélectionnée incompatible.')
            g=c.execute('SELECT * FROM grants WHERE id=?',(sel[0],)).fetchone()
    if not g or g['state']!='active' or g['starts']>time.time() or (g['expires'] and g['expires']<=time.time()):raise HTTPException(403,'Délégation inactive ou expirée.')
    member(g['owner'])
    key=c.execute('SELECT * FROM credentials WHERE id=?',(g['credential'],)).fetchone()
    if not key or key['state']!='active' or key['owner']!=g['owner'] or key['space']!=ctx['space'] or g['space']!=ctx['space'] or g['party']!=ctx['party']:raise HTTPException(403,'Périmètre financier incompatible.')
    if ctx['phase'] not in json.loads(g['roles']) or payload.get('model') not in json.loads(g['models']) or payload.get('service_tier','default') not in json.loads(g['modes']):raise HTTPException(403,'Fonction, modèle ou mode non délégué.')
    if payload.get('model') not in CATALOG['models'] or payload.get('service_tier','default') not in CATALOG['modes']:raise HTTPException(422,'Tarif non disponible.')
    return g,key

def bound(payload):
    allowed={'model','messages','max_completion_tokens','service_tier','reasoning_effort','response_format','stream','stream_options','temperature'}
    if set(payload)-allowed or payload.get('stream'):raise HTTPException(422,'Transport texte borné uniquement.')
    messages=payload.get('messages')
    if not isinstance(messages,list) or any(not isinstance(m,dict) or not isinstance(m.get('content'),str) or m.get('role') not in ['system','user','assistant'] for m in messages):raise HTTPException(422,'Messages texte requis.')
    size=len(json.dumps(payload).encode('utf-8'));out=payload.get('max_completion_tokens')
    if size>64000 or not isinstance(out,int) or not 64<=out<=8192:raise HTTPException(422,'Requête ou sortie hors borne qualifiée.')
    # Every UTF-8 byte may be a token + conservative framing. Below long-context threshold.
    return (size+4096)*250+out*500+1000

def reserve(context,payload):
    ctx={k:str(context.get(k) or '') for k in ['space','party','sid','account','command','phase','run','step']}
    recovery=str(context.get('capacityRecovery') or '')=='1'
    if recovery:
        ctx['capacityRecovery']='1'
    if str(context.get('recoveryGrantId') or '').strip():
        ctx['recoveryGrantId']=str(context.get('recoveryGrantId') or '').strip()
    ctx['timeoutSeconds']=float(context.get('timeoutSeconds',180))
    with admission_db() as c:
        author=c.execute('SELECT account FROM financial_context WHERE party=? AND native=? AND command=? LIMIT 1',(ctx['party'],ctx['sid'],ctx['command'])).fetchone()
        if author and author[0]!=ctx['account']:raise HTTPException(409,'Cette commande appartient à un autre auteur; aucune nouvelle tentative.')
        # Idempotent replay must re-bind the already chosen financier before any
        # share-pool rotation; otherwise a cursor advance would silently switch owners.
        prior_bind=None
        if not recovery:
            prior_bind=c.execute(
                "SELECT a.*,f.grant_id,f.request_hash,f.request_key FROM attempts a JOIN financial_context f ON f.attempt=a.id WHERE f.space=? AND f.party=? AND f.native=? AND f.account=? AND f.command=? AND f.phase=? ORDER BY a.started DESC,a.id DESC LIMIT 1",
                (ctx['space'],ctx['party'],ctx['sid'],ctx['account'],ctx['command'],ctx['phase']),
            ).fetchone()
        if prior_bind is not None:
            g,credential=validate(c,ctx,payload,grant_id=prior_bind['grant_id'])
        else:
            # validate may align model/tier to the share pool or recovery grant; hash the
            # payload that is actually reserved so idempotent repeats never drift.
            g,credential=validate(c,ctx,payload)
        request_hash=hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        # Step UUIDs can change on lost HTTP response: command+phase+request defines same work.
        key=hashlib.sha256(json.dumps([ctx[k] for k in ['space','party','sid','account','command','phase']]+[request_hash]).encode()).hexdigest()
        amount=bound(payload)
        # A same-hash replay is idempotent. A different hash while an open/uncertain
        # attempt exists is refused. Capacity recovery uses a distinct hash (tier change)
        # only after the prior attempt was closed as failed_capacity.
        prior_open=c.execute("SELECT 1 FROM financial_context f JOIN attempts a ON a.id=f.attempt WHERE f.space=? AND f.party=? AND f.native=? AND f.command=? AND f.phase=? AND f.request_hash!=? AND a.status IN ('reserved','engaged','uncertain')",(ctx['space'],ctx['party'],ctx['sid'],ctx['command'],ctx['phase'],request_hash)).fetchone()
        if prior_open:raise HTTPException(409,'Une tentative de cette commande a une issue non confirmée. Aucun nouvel envoi.')
        if prior_bind is not None:
            if prior_bind['grant_id']!=g['id']:
                raise HTTPException(409,'Répétition de commande incompatible avec le financeur déjà retenu.')
            if prior_bind['request_key']==key or prior_bind['request_hash']==request_hash:
                return internal_attempt(prior_bind)
            raise HTTPException(409,'Répétition de commande incompatible avec la demande déjà financée.')
        old=c.execute('SELECT a.*,f.grant_id FROM attempts a JOIN financial_context f ON f.attempt=a.id WHERE f.request_key=?',(key,)).fetchone()
        if old:
            if old['grant_id']!=g['id']:
                raise HTTPException(409,'Répétition de commande incompatible avec le financeur déjà retenu.')
            return internal_attempt(old)
        from beta.qualification_mandate import check as qualification_check
        qualification_check(c,ctx,payload,g,amount)
        if _grant_remaining(c,g['id'])<amount:raise HTTPException(409,'Plafond atteint : aucun envoi.')
        if _credential_remaining(c,credential['id'])<amount:raise HTTPException(409,'Plafond atteint : aucun envoi.')
        attempt=str(uuid.uuid4()).replace('-','');now=regie.utc()
        p={'simulation':os.environ.get('TALEVYR_LOT14_SIMULATION')=='1','provider':'openai','currency':'USD','connectionAlias':credential['alias'],'request':regie.clean(payload),'pricingDate':CATALOG['pricingDate'],'pricingApplied':'Borne Standard sans réduction de cache, entrée 12h .25 USD/M, sortie .50 USD/M','context':ctx,'policy':{'method':'staged_provider_v1' if ctx['phase'] in regie.PREPARATION_PHASES else 'on_demand_v1','model':payload['model'],'serviceTier':payload.get('service_tier','default'),'requestTimeoutSeconds':ctx['timeoutSeconds'],'maxOutputTokens':payload['max_completion_tokens'],'maxAttempts':1,'fallbacks':[]},'boundCalculation':{'wireBytes':len(json.dumps(payload).encode('utf-8')),'framingTokenMargin':4096,'inputUSDPerMillion':'0.25','outputUSDPerMillion':'0.50','cacheDiscountAssumed':False},'usage':None,'response':None,'applicationSha':os.environ.get('TALEVYR_APP_SHA','non capturé')}
        c.execute('INSERT INTO attempts(id,run,step,sid,phase,status,bound,started,payload) VALUES (?,?,?,?,?,?,?,?,?)',(attempt,ctx['run'],ctx['step'],ctx['sid'],ctx['phase'],'reserved',float(usd(amount)),now,json.dumps(p,ensure_ascii=False)))
        c.execute('INSERT INTO financial_context(attempt,owner,credential,grant_id,grant_revision,space,party,native,account,command,phase,request_hash,bound_nusd,context,request_key) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(attempt,g['owner'],g['credential'],g['id'],g['revision'],ctx['space'],ctx['party'],ctx['sid'],ctx['account'],ctx['command'],ctx['phase'],request_hash,amount,json.dumps(ctx),key))
    return get_attempt(attempt)

def internal_attempt(r):
    p=json.loads(r['payload']);return {'id':r['id'],'status':r['status'],'response':p.get('response'),'applicationAllowed':p.get('applicationAllowed',False)}
def get_attempt(ident):
    with db() as c:r=c.execute('SELECT * FROM attempts WHERE id=?',(ident,)).fetchone()
    if not r:raise HTTPException(404,'Tentative inconnue.')
    return internal_attempt(r)
def engage(ident):
    with admission_db() as c:
        r=c.execute('SELECT a.*,f.context,f.grant_id,f.grant_revision,f.credential,f.bound_nusd FROM attempts a JOIN financial_context f ON a.id=f.attempt WHERE a.id=?',(ident,)).fetchone()
        if not r or r['status']!='reserved':raise HTTPException(409,'Tentative engagée ou incertaine : aucun renvoi automatique.')
        p=json.loads(r['payload']);g,key=validate(c,json.loads(r['context']),p['request'],r['grant_id'])
        if g['revision']!=r['grant_revision']:raise HTTPException(409,'Délégation modifiée : nouvelle décision requise.')
        from beta.qualification_mandate import check as qualification_check
        qualification_check(c,json.loads(r['context']),p['request'],g,r['bound_nusd'],existing_attempt=ident)
        # Resolve only after authorization. Persist engagement before handing secret to sender.
        secret=secret_path(key['id']).read_text()
        c.execute("UPDATE attempts SET status='engaged' WHERE id=?",(ident,))
    return secret

def _definitive_provider_failure(error):
    """HTTP/provider errors with no established usage must not freeze the command as uncertain."""
    text=str(error or '')
    markers=('openai_http_429','openai_http_400','openai_http_401','openai_http_403','openai_http_404',
             'http 429','http 400','http 401','http 403','http 404',
             'resource_unavailable','flex does not have sufficient resources','insufficient_quota')
    lowered=text.lower()
    return any(marker in lowered for marker in markers)


def finish(ident,response=None,error=None,definitive_failure=None):
    with admission_db() as c:
        r=c.execute('SELECT a.*,f.context FROM attempts a JOIN financial_context f ON a.id=f.attempt WHERE a.id=?',(ident,)).fetchone()
        if not r or r['status'] not in ['engaged','uncertain']:raise HTTPException(409,'État de tentative incompatible.')
        p=json.loads(r['payload']);ctx=json.loads(r['context']);usage=(response or {}).get('usage');cost=None
        served=(response or {}).get('service_tier')
        if served in ['flex','default'] and isinstance(usage,dict) and all(isinstance(usage.get(k),int) and usage[k]>=0 for k in ['prompt_tokens','completion_tokens']):
            total,out=usage['prompt_tokens'],usage['completion_tokens'];cached=(usage.get('prompt_tokens_details') or {}).get('cached_tokens',0)
            if isinstance(cached,int) and 0<=cached<=total:
                req_model=str(((p.get('request') or {}).get('model')) or (response or {}).get('model') or 'gpt-6-luna')
                family='gpt-5-nano' if 'gpt-5-nano' in req_model and 'gpt-5.4' not in req_model else ('gpt-5.4-nano' if 'gpt-5.4-nano' in req_model else 'gpt-6-luna')
                rates=(MODEL_RATES.get(family) or MODEL_RATES['gpt-6-luna'])[served]
                cost=int((Decimal(total-cached)*Decimal(str(rates['in']))+Decimal(cached)*Decimal(str(rates['cache']))+Decimal(out)*Decimal(str(rates['out']))).to_integral_value(rounding=ROUND_CEILING))
        allowed=response is not None
        try:cp_authority(c,ctx)
        except HTTPException:allowed=False
        # Admission can finish after revocation, but no silent narrative application.
        f=c.execute('SELECT grant_id FROM financial_context WHERE attempt=?',(ident,)).fetchone();g=c.execute('SELECT state FROM grants WHERE id=?',(f[0],)).fetchone()
        if not g or g[0]!='active':allowed=False
        full_grant=c.execute('SELECT modes FROM grants WHERE id=?',(f[0],)).fetchone()
        if response is not None and (served not in json.loads(full_grant[0]) if full_grant else True):allowed=False
        if cost is not None:
            req_model=str(((p.get('request') or {}).get('model')) or (response or {}).get('model') or 'gpt-6-luna')
            family='gpt-5-nano' if 'gpt-5-nano' in req_model and 'gpt-5.4' not in req_model else ('gpt-5.4-nano' if 'gpt-5.4-nano' in req_model else 'gpt-6-luna')
            rates=(MODEL_RATES.get(family) or MODEL_RATES['gpt-6-luna'])[served]
            p['ratesAppliedUSDPerMillion']={'input':rates['label_in'],'cacheRead':rates['cache']/1000.0,'output':rates['label_out'],'modelFamily':family}
            p['pricingApplied']='Estimation haute '+served+'; entrée hors cache lu à la borne écriture12h lorsque non distinguée, sortie totale raisonnement inclus'
            d=usage.get('prompt_tokens_details') or {}
            p['usageBreakdown']={'ordinaryInput':'non capturé' if 'cache_write_tokens' not in d else max(0,total-cached-int(d['cache_write_tokens'])),'cacheRead':cached,'cacheWrite':d.get('cache_write_tokens','non capturé'),'cacheWriteDuration':'non capturé','outputTotal':out,'reasoningSubset':(usage.get('completion_tokens_details') or {}).get('reasoning_tokens','non capturé')}
        definitive=bool(definitive_failure) if definitive_failure is not None else (response is None and _definitive_provider_failure(error))
        p.update(simulation=bool(p.get('simulation') or (response or {}).get('_talevyr_simulation')),response=regie.clean(response),usage=usage,error=regie.clean_technical_error(error) if error else None,applicationAllowed=allowed,servedModel=(response or {}).get('model'),servedTier=(response or {}).get('service_tier'),definitiveFailure=definitive if response is None else False)
        if response is not None:
            status='completed'
            application='eligible' if allowed else 'held'
            stored_cost=cost
        elif definitive:
            # Capacity/auth refusals establish that no billable usage occurred; release the bind
            # so the same command may recover on an authorized alternate tier.
            status='failed_capacity'
            application='released'
            stored_cost=0
            cost=0
        else:
            status='uncertain'
            application='held'
            stored_cost=cost
        c.execute('UPDATE attempts SET status=?,cost=?,ended=?,payload=? WHERE id=?',(status,float(usd(stored_cost)) if stored_cost is not None else None,regie.utc(),json.dumps(regie.clean(p),ensure_ascii=False),ident))
        c.execute('UPDATE financial_context SET cost_nusd=?,application=? WHERE attempt=?',(stored_cost,application,ident))
    try:
        from beta.finance_telemetry import queue_attempt
        queue_attempt(ident) # durable local queue only, never network in the response path
    except Exception:pass # authority survives; explicit runner can reconcile by attempt ID
    return {'id':ident,'status':status,'applicationAllowed':allowed,'cost':usd(cost) if cost is not None else None,'definitiveFailure':bool(definitive) if response is None else False,'grantId':f[0] if f else None}


def spend(owner=None,party=None):
    with db() as c:
        q='SELECT a.*,f.owner,f.credential,f.grant_id,f.space,f.party,f.bound_nusd,f.cost_nusd,f.application FROM attempts a JOIN financial_context f ON a.id=f.attempt WHERE 1=1';args=[]
        if owner:q+=' AND f.owner=?';args.append(owner)
        if party:q+=' AND f.party=?';args.append(party)
        rows=[]
        for r in c.execute(q+' ORDER BY a.started,a.id',args):
            p=json.loads(r['payload']);req=p.get('request') or {};resp=p.get('response') or {};usage=p.get('usage') or {}
            rows.append({'attempt_id':r['id'],'run_id':r['run'],'step_id':r['step'],'campaign_id':r['sid'],'party':r['party'],'space':r['space'],'connection':r['credential'],'connection_alias':p['connectionAlias'],'grant':r['grant_id'],'role_id':r['phase'],'role':r['phase'],'phase':'préparation' if r['phase'] in regie.PREPARATION_PHASES else 'jeu','model':req.get('model'),'provider':'openai','requested_mode':req.get('service_tier','default'),'served_mode':resp.get('service_tier','non capturé'),'status':r['status'],'started_utc':r['started'],'ended_utc':r['ended'],'duration_seconds':(datetime.fromisoformat(r['ended'])-datetime.fromisoformat(r['started'])).total_seconds() if r['ended'] else None,'estimated_cost':float(usd(r['cost_nusd'])) if r['cost_nusd'] is not None else None,'reservation':float(usd(r['bound_nusd'])) if r['cost_nusd'] is None else None,'costUsd':usd(r['cost_nusd']) if r['cost_nusd'] is not None else None,'reservationUsd':usd(r['bound_nusd']) if r['cost_nusd'] is None else None,'currency':'USD','usage_raw':usage,'input_tokens':usage.get('prompt_tokens'),'output_tokens':usage.get('completion_tokens'),'simulation':bool(p.get('simulation')),'application':r['application'],'pricing_date':p.get('pricingDate'),'rates':p.get('ratesAppliedUSDPerMillion'),'calculation':p.get('pricingApplied'),'cache_write_tokens':(usage.get('prompt_tokens_details') or {}).get('cache_write_tokens'),'cached_input_tokens':(usage.get('prompt_tokens_details') or {}).get('cached_tokens'),'reasoning_tokens':(usage.get('completion_tokens_details') or {}).get('reasoning_tokens'),'uncertainty':'Estimation, pas une facture' if r['cost_nusd'] is not None else 'Usage inconnu, réservation conservée'})
        known=sum(r['cost_nusd'] or 0 for r in c.execute(q,args));held=sum(r['bound_nusd'] for r in c.execute(q,args) if r['cost_nusd'] is None)
    return {'rows':rows,'estimatedUsd':usd(known),'reservationsUsd':usd(held),'unknownAttempts':sum(r['costUsd'] is None for r in rows),'currency':'USD','coverage':'Collecte centralisée lot14; archives antérieures conservées à leur source.'}

def install(api):
    app=api.app
    @app.get('/finance')
    def page(req:Request):api.user(req);return FileResponse(api.CODE_ROOT/'beta/finance.html')
    @app.get('/finance-ui.js')
    def script(req:Request):api.user(req);return FileResponse(api.CODE_ROOT/'beta/finance_ui.js',media_type='application/javascript')
    @app.get('/api/beta/finance')
    def overview(req:Request):
        u=api.user(req)
        with s.db() as cp:
            s.current(cp,u);spaces=[dict(r) for r in cp.execute('SELECT p.id,p.name,m.role FROM spaces p JOIN memberships m ON p.id=m.space WHERE m.user=? AND m.active=1',(u['id'],))];parties=[dict(r) for r in cp.execute('SELECT p.id,p.space,p.name,p.status FROM parties p JOIN memberships m ON m.space=p.space WHERE m.user=? AND m.active=1 AND (m.role IN (\'owner\',\'organizer\') OR p.id IN (SELECT party FROM participants WHERE user=? AND active=1))',(u['id'],u['id']))]
        with db() as c:connections=[public_credential(r) for r in c.execute('SELECT * FROM credentials WHERE owner=?',(u['id'],))];grants=[public_grant(r) for r in c.execute('SELECT * FROM grants WHERE owner=?',(u['id'],))]
        return {'connections':connections,'grants':grants,'spend':spend(owner=u['id']),'catalog':CATALOG,'spaces':spaces,'parties':parties}
    @app.post('/api/beta/finance/connections')
    async def deposit(req:Request):
        u=api.user(req);b=await req.json()
        with s.db() as cp:s.membership(cp,u,b.get('space',''))
        if b.get('provider')!='openai':raise HTTPException(422,'Seul OpenAI texte est disponible.')
        ident=str(uuid.uuid4());ceiling=money(b.get('ceilingUsd','1'));alias=str(b.get('alias','')).strip()
        if not alias or len(alias)>80 or regie.clean_technical_error(alias)!=alias or regie.clean(alias)!=alias:raise HTTPException(422,'Alias non secret requis.')
        write_secret(ident,b.get('secret'))
        with db() as c:c.execute('INSERT INTO credentials VALUES (?,?,?,?,?,?,?,?)',(ident,u['id'],b['space'],alias,'openai','active',1,ceiling))
        write_probe(ident,{'verificationStatus':'untested','checkedAt':None,'detail':'Dépôt enregistré. Aucune authentification fournisseur n’a encore été tentée.','modelsVisible':False})
        return {'id':ident,'alias':alias,'state':'active','verificationStatus':'untested','authorization':'aucune — délégation distincte requise','authorizationTruth':'Déposée, non authentifiée','ceilingUsd':usd(ceiling)}
    @app.post('/api/beta/finance/connections/{ident}/probe')
    async def probe_connection(ident:str,req:Request):
        """Auth probe only: GET /v1/models. No chat completion, no financed role execution."""
        import httpx
        u=api.user(req)
        with db() as c:
            row=c.execute('SELECT * FROM credentials WHERE id=? AND owner=?',(ident,u['id'])).fetchone()
            if not row:raise HTTPException(404,'Connexion inconnue.')
            if row['state']=='revoked':raise HTTPException(409,'Connexion révoquée.')
        secret=secret_path(ident).read_text() if secret_path(ident).exists() else ''
        if not secret:raise HTTPException(409,'Secret absent; redéposez une clé.')
        checked_at=datetime.now(timezone.utc).isoformat()
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response=await client.get('https://api.openai.com/v1/models',headers={'Authorization':'Bearer '+secret})
        except httpx.HTTPError:
            write_probe(ident,{'verificationStatus':'unavailable','checkedAt':checked_at,'detail':'Fournisseur injoignable. Aucune génération n’a été demandée.','modelsVisible':False})
            with db() as c:row=c.execute('SELECT * FROM credentials WHERE id=? AND owner=?',(ident,u['id'])).fetchone()
            return public_credential(row)
        body=response.text[:400]
        if response.status_code in (401,403):
            write_probe(ident,{'verificationStatus':'auth_refused','checkedAt':checked_at,'detail':'Le fournisseur a refusé l’authentification.','modelsVisible':False})
        elif response.status_code==429:
            # Distinguish quota wording when present; otherwise rate limit.
            status='quota_exhausted' if 'insufficient_quota' in body else 'rate_limited'
            write_probe(ident,{'verificationStatus':status,'checkedAt':checked_at,'detail':'Limite fournisseur pendant le test d’authentification.','modelsVisible':False})
        elif response.status_code>=500:
            write_probe(ident,{'verificationStatus':'unavailable','checkedAt':checked_at,'detail':'Fournisseur indisponible pendant le test.','modelsVisible':False})
        elif response.status_code>=400:
            write_probe(ident,{'verificationStatus':'format_invalid','checkedAt':checked_at,'detail':'Réponse d’erreur fournisseur hors authentification claire.','modelsVisible':False})
        else:
            try:models=response.json().get('data') or []
            except Exception:models=[]
            catalog_model='gpt-6-luna'
            ids={str(m.get('id') or '') for m in models if isinstance(m,dict)}
            if catalog_model and catalog_model not in ids and ids:
                write_probe(ident,{'verificationStatus':'model_unavailable','checkedAt':checked_at,'detail':'Authentification OK, mais le modèle catalogue bêta est absent de la liste.','modelsVisible':True})
            else:
                write_probe(ident,{'verificationStatus':'verified','checkedAt':checked_at,'detail':'Authentification vérifiée via listage des modèles. Aucune génération payante.','modelsVisible':True})
        with db() as c:row=c.execute('SELECT * FROM credentials WHERE id=? AND owner=?',(ident,u['id'])).fetchone()
        return public_credential(row)
    @app.api_route('/api/beta/finance/connections/{ident}',methods=['PATCH','DELETE'])
    async def connection(ident:str,req:Request):
        u=api.user(req);b=await req.json() if req.method=='PATCH' else {}
        with db() as c:
            c.execute('BEGIN IMMEDIATE');r=c.execute('SELECT * FROM credentials WHERE id=? AND owner=?',(ident,u['id'])).fetchone()
            if not r:raise HTTPException(404,'Connexion inconnue.')
            if req.method=='DELETE':c.execute("UPDATE credentials SET state='revoked',revision=revision+1 WHERE id=?",(ident,));c.execute("UPDATE grants SET state='revoked',revision=revision+1 WHERE credential=?",(ident,))
            else:
                if 'secret' in b:write_secret(ident,b['secret']);c.execute("UPDATE grants SET state='revoked',revision=revision+1 WHERE credential=?",(ident,))
                alias=str(b.get('alias',r['alias'])).strip()
                if not alias or len(alias)>80 or regie.clean(alias)!=alias or regie.clean_technical_error(alias)!=alias:raise HTTPException(422,'Alias non secret requis.')
                c.execute('UPDATE credentials SET alias=?,revision=revision+1 WHERE id=?',(alias,ident))
        return {'updated':True,'delegations':'remplacement révoque les autorisations précédentes'}
    @app.get('/api/beta/spaces/{space}/parties/{party}/financing')
    def funding(space:str,party:str,req:Request):
        u=api.user(req);s.party_access(u,space,party)
        try:s.party_access(u,space,party,organize=True);can_manage=True
        except HTTPException:can_manage=False
        with db() as c:grants=[public_grant(r) for r in c.execute('SELECT * FROM grants WHERE party=? AND space=?',(party,space))];selections=[dict(r) for r in c.execute('SELECT * FROM selections WHERE party=?',(party,))]
        if not can_manage:grants=[g for g in grants if g['owner']==u['id']];selections=[x for x in selections if x['grant_id'] in {g['id'] for g in grants}]
        shares=share_pool_map(party)
        if not can_manage:shares={role:[row for row in rows if row.get('owner')==u['id']] for role,rows in shares.items()}
        return {'party':party,'space':space,'grants':grants,'selections':selections,'selection':{x['role']:{'grantId':x['grant_id'],'model':x['model'],'mode':x['mode']} for x in selections},'sharePools':shares,'canManage':can_manage,'catalog':CATALOG,'status':'financé' if selections or shares else 'sans financement','financingModes':['single_connection','per_role_selection','shared_role_pool']}
    @app.post('/api/beta/spaces/{space}/parties/{party}/financing')
    async def grant(space:str,party:str,req:Request):
        u=api.user(req);s.party_access(u,space,party);b=await req.json()
        roles=b.get('roles',[]);models=b.get('models',[]);modes=b.get('modes',[])
        if not roles or set(roles)-set(ROLES) or not models or set(models)-set(CATALOG['models']) or not modes or set(modes)-set(CATALOG['modes']):raise HTTPException(422,'Fonctions, modèles et modes explicites requis.')
        ceiling=money(b.get('ceilingUsd'));expires=datetime.fromisoformat(b['expiresAt'].replace('Z','+00:00')).timestamp() if b.get('expiresAt') else None
        if expires and expires<=time.time():raise HTTPException(422,'Expiration passée.')
        request=str(b.get('requestId') or '')
        if not 8<=len(request)<=100:raise HTTPException(422,'Identifiant de consentement requis.')
        with db() as c:
            c.execute('BEGIN IMMEDIATE');key=c.execute("SELECT * FROM credentials WHERE id=? AND owner=? AND space=? AND state='active'",(b.get('credentialId'),u['id'],space)).fetchone()
            if not key:raise HTTPException(403,'Cette connexion ne vous appartient pas dans cette instance.')
            old=c.execute('SELECT * FROM grants WHERE owner=? AND request_id=?',(u['id'],request)).fetchone()
            if old:return public_grant(old)
            ident=str(uuid.uuid4());c.execute('INSERT INTO grants VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(ident,u['id'],key['id'],space,party,json.dumps(roles),json.dumps(models),json.dumps(modes),ceiling,time.time(),expires,'active',1,request))
            return public_grant(c.execute('SELECT * FROM grants WHERE id=?',(ident,)).fetchone())
    @app.patch('/api/beta/finance/grants/{ident}')
    async def adjust(ident:str,req:Request):
        u=api.user(req);b=await req.json()
        if set(b)-{'ceilingUsd','expiresAt'}:raise HTTPException(422,'Seuls plafond et expiration sont modifiables; nouveau consentement pour une autre portée.')
        with db() as c:
            c.execute('BEGIN IMMEDIATE');g=c.execute('SELECT * FROM grants WHERE id=? AND owner=?',(ident,u['id'])).fetchone()
            if not g:raise HTTPException(404,'Délégation inconnue.')
            limit=money(b['ceilingUsd']) if 'ceilingUsd' in b else g['ceiling']
            expiry=(datetime.fromisoformat(b['expiresAt'].replace('Z','+00:00')).timestamp() if b['expiresAt'] else None) if 'expiresAt' in b else g['expires']
            c.execute('UPDATE grants SET ceiling=?,expires=?,revision=revision+1 WHERE id=?',(limit,expiry,ident))
        return {'updated':True,'engagementsPreserved':True}
    @app.delete('/api/beta/finance/grants/{ident}')
    def revoke(ident:str,req:Request):
        u=api.user(req)
        with db() as c:
            r=c.execute('SELECT owner FROM grants WHERE id=?',(ident,)).fetchone()
            if not r or r[0]!=u['id']:raise HTTPException(404,'Délégation inconnue.')
            c.execute("UPDATE grants SET state='revoked',revision=revision+1 WHERE id=?",(ident,))
            # Only reservations positively not engaged are released; unknowns remain held.
            ids=[r[0] for r in c.execute("SELECT f.attempt FROM financial_context f JOIN attempts a ON a.id=f.attempt WHERE f.grant_id=? AND a.status='reserved'",(ident,))]
            for attempt in ids:c.execute("UPDATE attempts SET status='not_sent',cost=0 WHERE id=?",(attempt,));c.execute('UPDATE financial_context SET cost_nusd=0 WHERE attempt=?',(attempt,))
        return {'revoked':True,'releasedUnsent':len(ids),'engaged':'Les tentatives engagées peuvent encore coûter.'}
    @app.patch('/api/beta/spaces/{space}/parties/{party}/financing')
    async def select(space:str,party:str,req:Request):
        u=api.user(req);s.party_access(u,space,party,organize=True);b=await req.json()
        with db() as c:
            g=c.execute('SELECT * FROM grants WHERE id=? AND space=? AND party=? AND state=\'active\'',(b.get('grantId'),space,party)).fetchone()
            if not g or b.get('role') not in json.loads(g['roles']):raise HTTPException(403,'Moyen ou fonction non autorisé.')
            model=b.get('model','gpt-6-luna');mode=b.get('mode','flex')
            if model not in json.loads(g['models']) or mode not in json.loads(g['modes']):raise HTTPException(403,'Modèle ou mode non autorisé.')
            c.execute('INSERT INTO selections VALUES (?,?,?,?,?) ON CONFLICT(party,role) DO UPDATE SET grant_id=excluded.grant_id,model=excluded.model,mode=excluded.mode',(party,b['role'],g['id'],model,mode))
        return {'selected':True}
    @app.get('/api/beta/spaces/{space}/parties/{party}/financing/shares')
    def list_shares(space:str,party:str,req:Request):
        u=api.user(req);s.party_access(u,space,party)
        try:s.party_access(u,space,party,organize=True);can_manage=True
        except HTTPException:can_manage=False
        with db() as c:
            rows=[dict(r) for r in c.execute(
                "SELECT p.role,p.grant_id,p.model,p.mode,p.weight,g.owner FROM share_pools p JOIN grants g ON g.id=p.grant_id WHERE p.party=? AND g.space=? AND g.state='active'",(party,space))]
            grants={r['id']:public_grant(r) for r in c.execute('SELECT * FROM grants WHERE party=? AND space=?',(party,space))}
        # Never expose secrets; only public grant metadata + weights.
        public_rows=[]
        for row in rows:
            if not can_manage and row.get('owner')!=u['id']:
                continue
            g=grants.get(row['grant_id']) or {}
            public_rows.append({'role':row['role'],'grantId':row['grant_id'],'model':row['model'],'mode':row['mode'],'weight':int(row['weight'] or 1),'owner':row['owner'],'alias':g.get('alias'),'ceilingUsd':g.get('ceilingUsd')})
        return {'party':party,'shares':public_rows,'canManage':can_manage,'policy':'share_pool_v1','note':'Plusieurs joueurs peuvent financer la même famille de tâches avec consentement et plafond individuels.'}
    @app.post('/api/beta/spaces/{space}/parties/{party}/financing/shares')
    async def add_share(space:str,party:str,req:Request):
        u=api.user(req);s.party_access(u,space,party,organize=True);b=await req.json()
        role=b.get('role');grant_id=b.get('grantId')
        if role not in ROLES:raise HTTPException(422,'Fonction inconnue.')
        weight=int(b.get('weight') or 1)
        if weight<1 or weight>100:raise HTTPException(422,'Poids de partage invalide.')
        with db() as c:
            g=c.execute('SELECT * FROM grants WHERE id=? AND space=? AND party=? AND state=\'active\'',(grant_id,space,party)).fetchone()
            if not g or role not in json.loads(g['roles']):raise HTTPException(403,'Moyen ou fonction non autorisé.')
            model=b.get('model') or (json.loads(g['models'])[0] if json.loads(g['models']) else 'gpt-6-luna')
            mode=b.get('mode') or (json.loads(g['modes'])[0] if json.loads(g['modes']) else 'flex')
            if model not in json.loads(g['models']) or mode not in json.loads(g['modes']):raise HTTPException(403,'Modèle ou mode non autorisé.')
            c.execute('INSERT INTO share_pools(party,role,grant_id,model,mode,weight,cursor) VALUES (?,?,?,?,?,?,0) ON CONFLICT(party,role,grant_id) DO UPDATE SET model=excluded.model,mode=excluded.mode,weight=excluded.weight',(party,role,g['id'],model,mode,weight))
            grant_ref=g['id']
        return {'shared':True,'role':role,'grantId':grant_ref,'weight':weight}
    @app.delete('/api/beta/spaces/{space}/parties/{party}/financing/shares/{grant_id}/{role}')
    def remove_share(space:str,party:str,grant_id:str,role:str,req:Request):
        u=api.user(req);s.party_access(u,space,party,organize=True)
        with db() as c:
            c.execute('DELETE FROM share_pools WHERE party=? AND role=? AND grant_id=?',(party,role,grant_id))
        return {'removed':True}


def recheck(ident):
    with admission_db() as c:
        row=c.execute('SELECT a.*,f.context,f.grant_id FROM attempts a JOIN financial_context f ON a.id=f.attempt WHERE a.id=?',(ident,)).fetchone()
        if not row:raise HTTPException(404,'Tentative inconnue.')
        allowed=True
        try:cp_authority(c,json.loads(row['context']))
        except HTTPException:allowed=False
        g=c.execute('SELECT state FROM grants WHERE id=?',(row['grant_id'],)).fetchone()
        if not g or g[0]!='active':allowed=False
        return {'applicationAllowed':allowed,'status':row['status']}


def _attempt_commitment_nusd(status, cost_nusd, bound_nusd, application=''):
    """Single-attempt commitment toward a ceiling.

    Open or unresolved attempts hold their bound. Completed/failed attempts with a
    known cost count that cost once. Released capacity failures and never-sent
    rows commit nothing. Never double-count cost and bound for the same attempt.
    """
    st=str(status or '')
    app=str(application or '')
    if app=='released' or st in {'failed_capacity','not_sent','not_applied','cancelled'}:
        return 0
    if st in {'reserved','engaged','uncertain','unknown'}:
        return int(bound_nusd or 0)
    if cost_nusd is not None:
        return int(cost_nusd or 0)
    return int(bound_nusd or 0)


def _grant_remaining(c, grant_id):
    g=c.execute('SELECT ceiling FROM grants WHERE id=? AND state=\'active\'',(grant_id,)).fetchone()
    if not g:return 0
    # Conservatively include every attempt that may still bill: reserved, engaged,
    # uncertain/unknown, and completed costs. Each attempt is counted once.
    rows=c.execute(
        "SELECT a.status,f.cost_nusd,f.bound_nusd,f.application FROM financial_context f JOIN attempts a ON a.id=f.attempt WHERE f.grant_id=?",
        (grant_id,),
    ).fetchall()
    spent=sum(_attempt_commitment_nusd(r['status'], r['cost_nusd'], r['bound_nusd'], r['application']) for r in rows)
    return max(0,int(g['ceiling'] or 0)-int(spent or 0))


def _credential_remaining(c, credential_id):
    key=c.execute('SELECT ceiling FROM credentials WHERE id=? AND state=\'active\'',(credential_id,)).fetchone()
    if not key:return 0
    rows=c.execute(
        "SELECT a.status,f.cost_nusd,f.bound_nusd,f.application FROM financial_context f JOIN attempts a ON a.id=f.attempt WHERE f.credential=?",
        (credential_id,),
    ).fetchall()
    spent=sum(_attempt_commitment_nusd(r['status'], r['cost_nusd'], r['bound_nusd'], r['application']) for r in rows)
    return max(0,int(key['ceiling'] or 0)-int(spent or 0))


def pick_shared_financing(party, role):
    """Configuration C: rotate among consented grants sharing the same role family.

    Never silently switches mid-attempt; callers bind one grant per attempt.
    Returns None when no share pool is configured (caller falls back to selections).
    """
    with db() as c:
        rows=[dict(r) for r in c.execute(
            "SELECT p.party,p.role,p.grant_id,p.model,p.mode,p.weight,p.cursor,g.owner FROM share_pools p JOIN grants g ON g.id=p.grant_id WHERE p.party=? AND p.role=? AND g.state='active' ORDER BY p.grant_id",(party,role))]
        if not rows:return None
        eligible=[]
        for row in rows:
            remaining=_grant_remaining(c,row['grant_id'])
            if remaining<=0:continue
            eligible.append({**row,'remainingNusd':remaining})
        if not eligible:
            return {'exhausted':True,'role':role,'message':'Tous les financements partagés pour cette fonction sont épuisés.'}
        # Weighted round-robin using stored cursor on the first row of the pool.
        total_weight=sum(max(1,int(r.get('weight') or 1)) for r in eligible)
        cursor=int(rows[0].get('cursor') or 0)%max(1,total_weight)
        walk=0
        chosen=eligible[0]
        for row in eligible:
            walk+=max(1,int(row.get('weight') or 1))
            if cursor<walk:
                chosen=row
                break
        c.execute('UPDATE share_pools SET cursor=? WHERE party=? AND role=?',(int(rows[0].get('cursor') or 0)+1,party,role))
        return {'role':role,'grantId':chosen['grant_id'],'model':chosen['model'],'serviceTier':chosen['mode'],'owner':chosen['owner'],'remainingNusd':chosen['remainingNusd'],'policy':'share_pool_v1'}


def policies(party):
    """Primary role→model map used by generationCostPolicy.phases (Config A/B).

    When a role is financed only through a share pool, expose a representative
    model/tier so the engine can build a wire payload; the authoritative pick
    still happens inside reserve/validate.
    """
    result={}
    with db() as c:
        for r in c.execute("SELECT s.role,s.model,s.mode FROM selections s JOIN grants g ON s.grant_id=g.id WHERE s.party=? AND g.state='active'",(party,)):
            result[r['role']]={'model':r['model'],'serviceTier':r['mode']}
        for r in c.execute("SELECT p.role,p.model,p.mode FROM share_pools p JOIN grants g ON g.id=p.grant_id WHERE p.party=? AND g.state='active' ORDER BY p.grant_id",(party,)):
            if r['role'] not in result:
                result[r['role']]={'model':r['model'],'serviceTier':r['mode'],'financing':'share_pool'}
    return result


def share_pool_map(party):
    """Configuration C annotations — never mixed into phase policy keys."""
    shares={}
    with db() as c:
        for r in c.execute("SELECT p.role,p.grant_id,p.model,p.mode,p.weight,g.owner FROM share_pools p JOIN grants g ON g.id=p.grant_id WHERE p.party=? AND g.state='active'",(party,)):
            shares.setdefault(r['role'],[]).append({'grantId':r['grant_id'],'model':r['model'],'mode':r['mode'],'weight':int(r['weight'] or 1),'owner':r['owner']})
    return shares
