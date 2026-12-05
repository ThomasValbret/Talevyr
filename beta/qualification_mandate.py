"""Optional, fail-closed, isolated cognitive qualification mandate.

The production ledger remains the single financial authority. All new attempts
are admitted under its existing BEGIN IMMEDIATE transaction. A QA mandate may
only narrow that authority, never grant it. No credentials in the mandate.
"""
import hashlib
import json
import os
import stat
import time
from datetime import datetime
from decimal import Decimal
from pathlib import Path
import uuid
from fastapi import HTTPException

ENV='TALEVYR_COGNITIVE_MANDATE'
ROLES={'world_foundry','creative_critique','scenario_plan','npc_and_cast','opening_frame',
       'gm_presenter','npc_director','companion_director','rules_arbiter'}
# Existing financial bound is Standard .25/.50; do not admit a model that
# can exceed that envelope, even if its price is in the normal catalog.
MODELS={'gpt-6-luna','gpt-5-nano'}
FIELDS={'version','authorizationRef','applicationSha','space','parties','model','serviceTier',
        'expiresAt','ceilingUsd','maxAttempts','maxWireBytes','maxOutputTokens','roles'}

def refuse(message):
    raise HTTPException(409,'Qualification cognitive : '+message)

def _require(condition):
    if not condition:raise ValueError('invalid mandate')


def parse(raw, *, now=None, sha=None):
    try:
        m=json.loads(raw)
        _require(isinstance(m,dict) and set(m)==FIELDS and m['version']==1)
        _require(isinstance(m['authorizationRef'],str) and 8<=len(m['authorizationRef'])<=200)
        _require(len(m['applicationSha'])==40 and all(c in '0123456789abcdef' for c in m['applicationSha']))
        _require(m['applicationSha']==(sha if sha is not None else os.environ.get('TALEVYR_APP_SHA')))
        def ident(x):return isinstance(x,str) and str(uuid.UUID(x))==x
        _require(ident(m['space']) and isinstance(m['parties'],dict) and len(m['parties'])==2)
        _require(all(ident(k) and ident(v) for k,v in m['parties'].items()) and len(set(m['parties'].values()))==2)
        _require(m['model'] in MODELS and m['serviceTier'] in {'default','flex'})
        expiry=datetime.fromisoformat(m['expiresAt'].replace('Z','+00:00'))
        _require(expiry.tzinfo is not None and expiry.timestamp()>(time.time() if now is None else now))
        cap=Decimal(str(m['ceilingUsd']))
        _require(cap.is_finite() and 0<cap<=100 and cap*10**9==int(cap*10**9))
        for k,lo,hi in [('maxAttempts',1,200),('maxWireBytes',1024,64000),('maxOutputTokens',64,8192)]:
            _require(type(m[k]) is int and lo<=m[k]<=hi)
        _require(isinstance(m['roles'],list) and len(m['roles'])==len(set(m['roles'])) and set(m['roles'])<=ROLES)
        _require(set(ROLES)-{'companion_director'}<=set(m['roles']))
        return m
    except (ValueError,TypeError,KeyError,AssertionError,ArithmeticError,AttributeError):
        refuse('mandat absent, expiré ou invalide; aucun envoi.')

def load():
    path=os.environ.get(ENV)
    if path is None:return None
    try:
        p=Path(path)
        # Reject empty path, relative paths, symlinks, writable-by-others files.
        _require(path and p.is_absolute() and not p.is_symlink())
        _require(os.environ.get('TALEVYR_LOT14_SIMULATION')!='1')
        with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
            st=os.fstat(f.fileno())
            _require(stat.S_ISREG(st.st_mode) and not st.st_mode & 0o077 and st.st_size<=16000)
            raw=f.read(16001)
            _require(len(raw)<=16000)
    except (OSError,ValueError):
        refuse('fichier de mandat privé indisponible; aucun envoi.')
    return parse(raw),hashlib.sha256(raw).hexdigest()

def check(c,ctx,payload,grant,amount,*,existing_attempt=None):
    loaded=load()
    if loaded is None:return
    m,_=loaded
    if (ctx['space']!=m['space'] or m['parties'].get(ctx['party'])!=grant['id']
            or ctx['phase'] not in m['roles'] or payload.get('model')!=m['model']
            or payload.get('service_tier','default')!=m['serviceTier']
            or ctx.get('capacityRecovery')=='1'):
        refuse('périmètre, rôle, modèle ou service non autorisé.')
    if (len(json.dumps(payload).encode('utf-8'))>m['maxWireBytes']
            or type(payload.get('max_completion_tokens')) is not int
            or payload['max_completion_tokens']>m['maxOutputTokens']):
        refuse('borne de requête dépassée.')
    # Entire isolated ledger, not just one party: two sessions share one
    # authorized aggregate envelope. Count failed attempts as attempts too.
    rows=c.execute("""SELECT a.id,a.status,f.party,f.space,f.grant_id,f.cost_nusd,f.bound_nusd
                      FROM attempts a LEFT JOIN financial_context f ON f.attempt=a.id""").fetchall()
    committed=0
    for row in rows:
        if row['space']!=m['space'] or m['parties'].get(row['party'])!=row['grant_id']:
            refuse('registre non isolé ou tentative hors mandat.')
        if row['id']==existing_attempt:
            if row['status']!='reserved':refuse('tentative non réservée.')
            continue
        if row['status']!='completed' or row['cost_nusd'] is None:
            refuse('tentative non résolue ou échouée; revue requise, aucun nouvel envoi.')
        committed+=int(row['cost_nusd'])
    if len(rows)+(0 if existing_attempt else 1)>m['maxAttempts']:
        refuse('nombre maximal de tentatives atteint.')
    if committed+int(amount)>int(Decimal(str(m['ceilingUsd']))*10**9):
        refuse('plafond agrégé atteint.')
