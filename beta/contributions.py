"""Durable contribution reception outside fiction and outside long party locks.

Only the author reads this inbox. Narrative audits have their own GM authority.
Receiving, listing or cancelling never calls an engine or reserves provider money.
"""
import fcntl,json,time,uuid,re,hashlib
from contextlib import contextmanager
from fastapi import HTTPException,Request
from pydantic import BaseModel,ConfigDict,Field
from beta import store as s

OPEN=('received','waiting','dispatching','uncertain','needs_confirmation')
CANCELLABLE=('received','waiting')
LIMIT_AUTHOR=20
LIMIT_PARTY=100
SCENE_FIELDS={'expressionMode','expressionClass','addressedToActorId','targetActorId','actionId'}
PRIVATE_FIELDS={'topicId'}

class Submission(BaseModel):
    model_config=ConfigDict(extra='forbid')
    id:str=Field(min_length=8,max_length=80,pattern=r'^[A-Za-z0-9_-]+$')
    native:str=Field(min_length=1,max_length=160)
    actorId:str=Field(min_length=1,max_length=160)
    type:str
    text:str=Field(min_length=1,max_length=2000)
    revision:int=Field(ge=0)
    payload:dict=Field(default_factory=dict)
    audience:str
    supersedes:str=Field(default='',max_length=80,pattern=r'^[A-Za-z0-9_-]*$')

def canonical(value):return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def ensure_schema(c):
    c.executescript('''CREATE TABLE IF NOT EXISTS contributions(
      seq INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT NOT NULL,space TEXT NOT NULL,party TEXT NOT NULL,
      native TEXT NOT NULL,user TEXT NOT NULL,actor TEXT NOT NULL,type TEXT NOT NULL,text TEXT NOT NULL,
      payload TEXT NOT NULL,request TEXT NOT NULL,submitted_revision INTEGER NOT NULL,
      observed_context TEXT NOT NULL,requested_audience TEXT NOT NULL,decided_audience TEXT NOT NULL,
      received REAL NOT NULL,updated REAL NOT NULL,status TEXT NOT NULL,reason TEXT NOT NULL DEFAULT '',
      native_command TEXT NOT NULL,envelope TEXT,result TEXT,dispatch_started REAL,finished REAL,redacted INTEGER DEFAULT 0,
      UNIQUE(party,id));
      CREATE INDEX IF NOT EXISTS contributions_pending ON contributions(status,seq);
      CREATE INDEX IF NOT EXISTS contributions_author ON contributions(party,user,seq);
      CREATE TABLE IF NOT EXISTS contribution_views(
        party TEXT,user TEXT,native TEXT,revision INTEGER,actor TEXT,payload TEXT,created REAL,
        PRIMARY KEY(party,user,native,revision));''')
    # Portal and consumer may start together against the same existing store.
    # Serialize the schema check and ALTERs; the caller commits this short lock.
    c.execute('BEGIN IMMEDIATE')
    columns={r[1] for r in c.execute('PRAGMA table_info(contributions)')}
    for name,definition in [('redacted','INTEGER DEFAULT 0'),('supersedes',"TEXT NOT NULL DEFAULT ''"),('superseded_by',"TEXT NOT NULL DEFAULT ''"),('interpretation',"TEXT")]:
        if name not in columns:c.execute('ALTER TABLE contributions ADD COLUMN '+name+' '+definition)

def actor_access(c,u,space,party,*,bound=True):
    s.membership(c,u,space)
    p=c.execute('SELECT * FROM parties WHERE id=? AND space=?',(party,space)).fetchone()
    m=c.execute('SELECT * FROM participants WHERE party=? AND user=? AND active=1',(party,u['id'])).fetchone()
    if not p or not m:raise HTTPException(403,'Participation à cette partie requise.')
    if bound and (not m['actor'] or not m['cap']):raise HTTPException(409,'Ouvrez d’abord votre personnage dans cette partie.')
    waiting=c.execute('SELECT status FROM participant_state WHERE party=? AND user=?',(party,u['id'])).fetchone()
    if bound and waiting and waiting[0]=='awaiting_assignment':raise HTTPException(409,'Votre personnage attend une réassociation explicite.')
    return dict(p),dict(m)

def validate_submission(b):
    if b.type not in ('scene','private_question'):raise HTTPException(422,'Type non pris en charge : contribution en scène ou question sur vos connaissances.')
    expected='table' if b.type=='scene' else 'private_self'
    if b.audience!=expected:raise HTTPException(422,'Audience incompatible : la scène est partagée avec toute la table; la question de connaissance est privée.')
    fields=SCENE_FIELDS if b.type=='scene' else PRIVATE_FIELDS
    if set(b.payload)-fields or any(not isinstance(v,str) or len(v)>200 for v in b.payload.values()):raise HTTPException(422,'Paramètres de contribution non pris en charge.')
    if b.type=='scene' and b.payload.get('expressionMode','auto') not in ('auto','declared_intent','roleplay_utterance','table_talk'):
        raise HTTPException(422,'Choix Action/Parole non pris en charge.')
    if b.type=='scene' and b.payload.get('expressionClass','auto') not in ('auto','conversation','roleplay_utterance','table_talk','declared_intent'):
        raise HTTPException(422,'Mode non pris en charge pour la scène. Pour consulter vos connaissances, choisissez la question privée.')
    if b.type=='private_question' and not b.payload.get('topicId') and not b.text.strip().endswith('?'):
        raise HTTPException(422,'La question privée consulte ce que votre personnage sait. Formulez une question terminée par ?; une action mécanique secrète n’est pas prise en charge.')
    if not b.text.strip():raise HTTPException(422,'Votre contribution est vide.')

def cache_view(u,p,m,data):
    if not isinstance(data,dict):return
    revision=(data.get('authority') or {}).get('revision')
    if not isinstance(revision,int):return
    from beta.contribution_context import observations_from_projection
    cached=observations_from_projection(data,m['actor'])
    own=next((a for rows in ((data.get('state') or {}).get('actors') or {}).values() if isinstance(rows,list) for a in rows if isinstance(a,dict) and a.get('id')==m['actor']),{})
    cached['actorLabel']=str(own.get('name') or '')
    from branch_demo.regie import clean
    encoded=canonical(clean(cached))
    with s.db() as c:
        fresh,member=actor_access(c,u,p['space'],p['id'])
        if fresh['native']!=p['native'] or member['actor']!=m['actor']:return
        c.execute('INSERT OR REPLACE INTO contribution_views VALUES (?,?,?,?,?,?,?)',(p['id'],u['id'],p['native'],revision,m['actor'],encoded,time.time()))
        c.execute('DELETE FROM contribution_views WHERE party=? AND user=? AND native=? AND revision NOT IN (SELECT revision FROM contribution_views WHERE party=? AND user=? AND native=? ORDER BY revision DESC LIMIT 20)',(p['id'],u['id'],p['native'],p['id'],u['id'],p['native']))

def dependencies(observed,actor,type,payload):
    from beta.contribution_context import dependencies_from_observations
    return dependencies_from_observations(observed,payload,type)


def player_result(row,result):
    """Project only the author's user-facing result, never the full native state."""
    if not isinstance(result,dict):return {'kind':'unavailable','text':'Aucune réponse conservée.'}
    if row['type']=='private_question':
        answer=result.get('answer') or {}
        text=(answer.get('answer') if isinstance(answer,dict) else answer)
        if not isinstance(text,str) or not text.strip():return {'kind':'receipt_without_answer','text':'Reçu conservé, sans réponse disponible.'}
        return {'kind':'private_answer','text':text[:4000],'provenance':_result_provenance(result)}
    state=result.get('state') if isinstance(result.get('state'),dict) else {}
    resolution=result.get('lastResolution') or state.get('lastResolution') or {}
    beat=resolution.get('conversationBeat') if isinstance(resolution,dict) else {}
    parts=[]
    if isinstance(beat,dict):
        for key in ('gmText','responderText'):
            value=beat.get(key)
            if isinstance(value,str) and value.strip():parts.append(value.strip())
    if not parts and isinstance(resolution,dict):
        value=resolution.get('message')
        if isinstance(value,str) and value.strip():parts.append(value.strip())
    text='\n\n'.join(parts)
    if not text:return {'kind':'receipt_without_response','text':'Résultat conservé; aucun texte de réponse disponible.'}
    return {'kind':'scene_response','text':text[:4000],'provenance':_result_provenance(result)}

def _result_provenance(result):
    state=result.get('state') if isinstance(result.get('state'),dict) else {}
    resolution=result.get('lastResolution') or state.get('lastResolution') or {}
    beat=resolution.get('conversationBeat') if isinstance(resolution,dict) else {}
    sources=' '.join(str(beat.get(key) or '') for key in ('gmSource','responderSource')).lower() if isinstance(beat,dict) else ''
    if 'fixture' in sources or 'simulation' in sources or 'qa:' in sources:return 'simulation'
    if 'provider:' in sources:return 'provider'
    if 'fallback' in sources:return 'fallback'
    return 'not_attested'

def result_summary(row,result):
    return player_result(row,result)['text']

def can_reformulate(row):
    # An explicit retry belongs to a fresh command, never to an envelope that
    # might already have crossed the transport boundary.
    return row['status']=='needs_confirmation' and row['dispatch_started'] is None and not row['envelope'] and not row['superseded_by']

def public_row(row,current_native):
    from branch_demo.regie import clean
    stored_result=clean(json.loads(row['result'])) if row['result'] else None
    result=player_result(row,stored_result) if stored_result is not None else None
    return {'id':row['id'],'seq':row['seq'],'space':row['space'],'party':row['party'],'native':row['native'],
            'actorId':row['actor'],'actorLabel':str(json.loads(row['observed_context']).get('actorLabel') or ''),'type':row['type'],'text':row['text'],'revision':row['submitted_revision'],
            'audience':{'requested':row['requested_audience'],'decided':row['decided_audience'],'label':'Toute la table' if row['decided_audience']=='table' else 'Vous et les personnes habilitées MJ'},
            'receivedAt':row['received'],'updatedAt':row['updated'],'status':row['status'],'reason':row['reason'],
            'nativeCommandId':row['native_command'],'result':result,'resultSummary':result.get('text','') if row['status']=='done' and result else '',
            'interpretation':json.loads(row['interpretation']) if 'interpretation' in row.keys() and row['interpretation'] else None,
            'contentRedacted':bool(row['redacted']),'canCancel':row['status'] in CANCELLABLE or can_reformulate(row),'historicalBranch':row['native']!=current_native,
            'supersedes':row['supersedes'],'supersededBy':row['superseded_by'],'canReformulate':can_reformulate(row),
            'originalKnownPosition':json.loads(row['observed_context']).get('actorLocation'),
            'contextAtDeposit':dependencies(json.loads(row['observed_context']),row['actor'],row['type'],json.loads(row['payload']))}

def submit(u,space,party,b):
    validate_submission(b)
    # Preserve hashes of pre-lot17 envelopes when the optional link is absent.
    request_body=b.model_dump()
    if not b.supersedes:request_body.pop('supersedes')
    request=hashlib.sha256(canonical(request_body).encode()).hexdigest();now=time.time()
    from branch_demo.regie import clean
    text=clean(b.text);payload=clean(b.payload);redacted=text!=b.text or payload!=b.payload
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');p,m=actor_access(c,u,space,party,bound=False)
        old=c.execute('SELECT * FROM contributions WHERE party=? AND id=?',(party,b.id)).fetchone()
        if old:
            if old['user']!=u['id']:raise HTTPException(409,'Identifiant de contribution indisponible.')
            if old['request']!=request:raise HTTPException(409,'Cet identifiant appartient à une autre demande. Votre brouillon est conservé.')
            return public_row(old,p['native'])
        p,m=actor_access(c,u,space,party)
        if b.native!=p['native']:raise HTTPException(409,'La branche a changé. Relisez la partie avant de déposer votre intention.')
        if b.actorId!=m['actor']:raise HTTPException(403,'Autre personnage interdit.')
        cached=c.execute('SELECT * FROM contribution_views WHERE party=? AND user=? AND native=? AND revision=? AND actor=?',(party,u['id'],b.native,b.revision,b.actorId)).fetchone()
        if not cached:raise HTTPException(409,'Relisez votre projection avant le dépôt : son contexte n’est pas attesté.')
        if b.supersedes:
            original=c.execute('SELECT * FROM contributions WHERE party=? AND id=? AND user=?',(party,b.supersedes,u['id'])).fetchone()
            if not original:raise HTTPException(404,'Intention d’origine introuvable.')
            if not can_reformulate(original):raise HTTPException(409,'Cette intention ne peut pas être reprise : elle a déjà été engagée, annulée ou remplacée. Conservez son reçu; aucun renvoi automatique.')
            if original['actor']!=b.actorId:raise HTTPException(403,'Une intention ne peut pas être réattribuée à un autre personnage.')
            if original['type']!=b.type or original['decided_audience']!=b.audience:raise HTTPException(409,'La reprise conserve le type et l’audience de l’intention d’origine. Aucun partage implicite.')
        slots=','.join('?' for _ in OPEN)
        # Replacing an unengaged clarification swaps one occupied slot atomically.
        author_count=c.execute(f"SELECT count(*) FROM contributions WHERE party=? AND user=? AND length(superseded_by)=0 AND status IN ({slots}) AND id<>?",(party,u['id'],*OPEN,b.supersedes or '')).fetchone()[0]
        party_count=c.execute(f"SELECT count(*) FROM contributions WHERE party=? AND length(superseded_by)=0 AND status IN ({slots}) AND id<>?",(party,*OPEN,b.supersedes or '')).fetchone()[0]
        if author_count>=LIMIT_AUTHOR or party_count>=LIMIT_PARTY:
            raise HTTPException(429,'Boîte de réception pleine. Votre brouillon est conservé; annulez une contribution en attente ou attendez sa résolution.')
        native='contribution-'+uuid.uuid5(uuid.NAMESPACE_URL,space+':'+party+':'+u['id']+':'+b.id).hex
        c.execute('INSERT INTO contributions(id,space,party,native,user,actor,type,text,payload,request,submitted_revision,observed_context,requested_audience,decided_audience,received,updated,status,reason,native_command,redacted) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(b.id,space,party,b.native,u['id'],b.actorId,b.type,text,canonical(payload),request,b.revision,cached['payload'],b.audience,b.audience,now,now,'received','Reçue durablement; traitement à venir.'+(' Secrets techniques expurgés avant enregistrement.' if redacted else ''),native,int(redacted)))
        if b.type=='scene':
            from branch_demo.table_intents import interpret_contribution
            decision=interpret_contribution(text,payload.get('expressionMode','auto'),legacy_class=payload.get('expressionClass') if 'expressionMode' not in payload else None)
            payload['expressionClass']=decision['retainedClass']
            clarify=decision['status']=='clarify'
            c.execute('UPDATE contributions SET interpretation=?,payload=?,status=?,reason=? WHERE party=? AND id=?',
                      (canonical(decision),canonical(payload),'needs_confirmation' if clarify else 'received',decision['question'] if clarify else 'Reçue durablement; traitement à venir.',party,b.id))
        if b.supersedes:
            c.execute('UPDATE contributions SET supersedes=? WHERE party=? AND id=?',(b.supersedes,party,b.id))
            c.execute('UPDATE contributions SET superseded_by=?,updated=? WHERE seq=?',(b.id,now,original['seq']))
        row=c.execute('SELECT * FROM contributions WHERE party=? AND id=?',(party,b.id)).fetchone()
        return public_row(row,p['native'])

def consult(u,space,party,ident=None):
    with s.db() as c:
        p,_=actor_access(c,u,space,party,bound=False)
        if ident:
            row=c.execute('SELECT * FROM contributions WHERE party=? AND id=? AND user=?',(party,ident,u['id'])).fetchone()
            if not row:raise HTTPException(404,'Contribution introuvable.')
            return public_row(row,p['native'])
        # Admission bounds open entries to20 per author. Preserve all of them
        # alongside the latest100 rows, so a long wait cannot disappear behind
        # later completed questions. Old closed details remain addressable.
        rows=c.execute("SELECT * FROM contributions WHERE party=? AND user=? AND (status IN ('received','waiting','dispatching','uncertain') OR (status='needs_confirmation' AND length(superseded_by)=0) OR seq IN (SELECT seq FROM contributions WHERE party=? AND user=? ORDER BY seq DESC LIMIT 100)) ORDER BY seq DESC",(party,u['id'],party,u['id'])).fetchall()
        return {'contributions':[public_row(row,p['native']) for row in rows]}

def cancel(u,space,party,ident):
    with s.db() as c:
        c.execute('BEGIN IMMEDIATE');p,_=actor_access(c,u,space,party,bound=False)
        row=c.execute('SELECT * FROM contributions WHERE party=? AND id=? AND user=?',(party,ident,u['id'])).fetchone()
        if not row:raise HTTPException(404,'Contribution introuvable.')
        if row['status']=='cancelled':return public_row(row,p['native'])
        if row['status'] not in CANCELLABLE and not can_reformulate(row):raise HTTPException(409,'Traitement déjà engagé ou intention remplacée : son annulation et l’effacement d’un effet ne sont pas garantis.')
        c.execute("UPDATE contributions SET status='cancelled',reason='Annulée avant traitement.',updated=? WHERE seq=?",(time.time(),row['seq']))
        return public_row(c.execute('SELECT * FROM contributions WHERE seq=?',(row['seq'],)).fetchone(),p['native'])

def install(api):
    app=api.app
    prefix='/api/beta/spaces/{space}/parties/{party}/contributions'
    @app.post(prefix,status_code=201)
    def admit(space:str,party:str,b:Submission,req:Request):return submit(api.user(req),space,party,b)
    @app.get(prefix)
    def listing(space:str,party:str,req:Request):return consult(api.user(req),space,party)
    @app.get(prefix+'/{ident}')
    def detail(space:str,party:str,ident:str,req:Request):return consult(api.user(req),space,party,ident)
    @app.post(prefix+'/{ident}/cancel')
    def cancellation(space:str,party:str,ident:str,req:Request):return cancel(api.user(req),space,party,ident)
