"""Lot 74: operator-driven real cognitive recipe, using only existing portal actions.

Pre-provision a disposable isolated stage and two fresh parties using the portal.
The mandatory private authorization file is shared with the actual provider
transport process. This tool cannot create grants, deposit keys or set prices.
Do not execute in CI, against production, or without a separate user mandate.
"""
from pathlib import Path
import argparse,hashlib,json,os,re,sqlite3,sys,time,uuid
from contextlib import closing
from urllib.parse import urlparse
import httpx
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

def read_private(path):
    p=Path(path)
    if not p.is_absolute() or p.is_symlink() or p.stat().st_mode & 0o077:
        raise RuntimeError('Private absolute file required')
    return p.read_bytes()

def dump(path,obj):
    # Exclusive private evidence, no overwrite and no artifact in Git.
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2)

def connection(path):
    c=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    c.row_factory=sqlite3.Row
    return c

def require(condition,label):
    if not condition:raise RuntimeError(label)

def main():
    parser=argparse.ArgumentParser()
    for name in ('mandate','accounts','plan','control','spaces','transport','url','ca','output'):
        parser.add_argument('--'+name,required=True)
    parser.add_argument('--phase',choices=['prepare','play'],required=True)
    parser.add_argument('--preparation-evidence',help='Private directory from completed preparation phase')
    parser.add_argument('--execute-authorized-real-inference',action='store_true')
    parser.add_argument('--long',action='store_true',help='Lot88 extended test matrix; same mandate and transport')
    parser.add_argument('--confirm-each',action='store_true',help='Explicit operator confirmation before each play step')
    a=parser.parse_args()
    require(a.execute_authorized_real_inference and os.environ.get('GITHUB_ACTIONS')!='true','Explicit real authorization required; never CI')
    os.umask(0o077)
    from qa.live_long_plan import validate_long_scenes, verify_step
    from beta.qualification_mandate import parse
    from branch_demo.regie import clean
    raw=read_private(a.mandate)
    sha=__import__('subprocess').check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    m=parse(raw,sha=sha)
    url=urlparse(a.url)
    require(url.scheme=='https' and url.hostname in ('localhost','127.0.0.1') and url.port and not url.username and not url.password and not url.path.rstrip('/') and not url.query and not url.fragment,'Dedicated loopback HTTPS only')
    control=Path(a.control).resolve();spaces=Path(a.spaces).resolve();sock=Path(a.transport).resolve()
    require(control.name=='control' and control.parent.name.startswith('talevyr-lot74-') and spaces==control.parent/'spaces' and sock==control/'transport'/'provider.sock','Dedicated lot74 stage only')
    out=Path(a.output).resolve()
    require(control.parent in out.parents and out!=control and control not in out.parents and not out.exists(),'New isolated evidence directory required')
    accounts=json.loads(read_private(a.accounts))
    plan=json.loads(read_private(a.plan))
    require(set(accounts)=={'owner','player'} and accounts['owner']['name']!=accounts['player']['name'] and set(plan)==set(m['parties']),'Two separate accounts and two authorized parties required')
    require(bool(a.preparation_evidence)==(a.phase=='play'),'Preparation evidence is required only for play phase')
    digest=hashlib.sha256(raw).hexdigest()
    bridge=(spaces/m['space']/'bridge').read_text().strip()
    with httpx.Client(transport=httpx.HTTPTransport(uds=str(sock)),base_url='http://transport',timeout=10) as t:
        r=t.get('/qualification/'+m['space'],headers={'X-Beta-Bridge':bridge})
        require(r.status_code==200 and r.json()=={'active':True,'sha':sha,'mandateDigest':hashlib.sha256(raw).hexdigest()},'Actual transport mandate does not match')
    clients={k:httpx.Client(base_url=a.url,verify=a.ca,trust_env=False,timeout=650) for k in accounts}
    def call(who,path,method='GET',body=None,status=200,command=None,revision=None):
        headers={'Origin':a.url,'X-Beta-CSRF':csrf.get(who,''),'Content-Type':'application/json'}
        if command:headers['X-Command-Id']=command
        if revision is not None:headers['X-Expected-Revision']=str(revision)
        r=clients[who].request(method,'/api/beta'+path,json=body,headers=headers)
        require(r.status_code==status,f'{method} {path.rsplit("/",1)[-1]}: HTTP {r.status_code}')
        return r.json()
    csrf={}
    def rows():
        with closing(connection(control/'finance.sqlite')) as c:
            return [dict(r) for r in c.execute('SELECT a.id,a.status,a.phase,a.payload,f.command,f.party,f.native,f.cost_nusd,f.bound_nusd FROM attempts a JOIN financial_context f ON f.attempt=a.id ORDER BY a.started,a.id')]
    def safe_ledger():
        result=rows()
        require(all(r['status']=='completed' and r['cost_nusd'] is not None and
                    (p:=json.loads(r['payload'])).get('applicationAllowed') is True and not p.get('simulation')
                    and p.get('servedTier')==m['serviceTier'] and (p.get('request') or {}).get('model')==m['model']
                    for r in result),'Unresolved, refused, failed or synthetic attempt; stop without retry')
        require(len(result)<=m['maxAttempts'] and sum(r['cost_nusd'] for r in result)<=int(__import__('decimal').Decimal(str(m['ceilingUsd']))*10**9),'Mandate exceeded; stop')
        return result
    def native(party):
        with closing(connection(control/'control.sqlite')) as c:
            row=c.execute('SELECT native,op FROM parties WHERE id=? AND space=?',(party,m['space'])).fetchone()
        require(row is not None,'Party outside stage')
        headers={'X-Beta-Bridge':bridge,'X-Beta-Space':m['space'],'X-Beta-Party':party,'X-Table-Capability':row['op']}
        with httpx.Client(transport=httpx.HTTPTransport(uds=str(spaces/m['space']/'run'/'engine.sock')),base_url='http://engine',timeout=90) as c:
            r=c.get('/api/play/sessions/'+row['native'],headers=headers)
            require(r.status_code==200,'Native operator state unavailable')
            return r.json()['state']
    def context(who,party):
        r=clients[who].get('/play',params={'space':m['space'],'party':party})
        match=re.search(r'const ctx=(\{.*?\});',r.text)
        require(r.status_code==200 and match,'Actor context unavailable')
        ctx=json.loads(match.group(1))
        require(ctx['synthetic'] and ctx['party']==party and ctx['space']==m['space'],'Not a synthetic QA seat')
        return ctx
    def prefix(party):return '/spaces/'+m['space']+'/parties/'+party
    def ep(ctx):return prefix(ctx['party'])+'/engine/api/play/sessions/'+ctx['native']
    def capture(name,data):
        dump(out/(name+'.json'),clean(data))
    def prove_attempts(party,before,command=None):
        new=[r for r in safe_ledger() if r['id'] not in before]
        require(all(r['party']==party for r in new),'Unrelated inference during isolated recipe')
        if command:require(all(r['command']==command for r in new),'Inference command mismatch')
        return new
    try:
        for who,account in accounts.items():
            r=call(who,'/login','POST',{'name':account['name'],'password':account['password']})
            csrf[who]=r['csrf']
        require(clients['owner'].get('/healthz').json()['sha']==sha,'Portal SHA mismatch')
        sp=call('owner','/spaces/'+m['space'])
        require(sp['space']['synthetic'] and sp['space']['status']=='ready','Not an isolated ready QA space')
        if a.phase=='prepare':
            require(not rows(),'Finance ledger must be fresh; no automatic resume or historical reuse')
            prior_preparation={}
        else:
            evidence=Path(a.preparation_evidence).resolve()
            require(control.parent in evidence.parents and evidence!=control and control not in evidence.parents,'Preparation evidence must remain in isolated stage')
            prior_preparation=json.loads(read_private(str(evidence/'prepared-summary.json')))
            require(prior_preparation['sha']==sha and prior_preparation['mandateDigest']==digest
                    and set(prior_preparation['parties'])==set(m['parties'])
                    and prior_preparation['attemptIds']==[r['id'] for r in safe_ledger()],
                    'Preparation evidence or ledger mismatch; no automatic retry')
        # Preflight both parties before first potentially paid request.
        worlds=set()
        required_scenes={'recall_partial','private_other','decline_hook','npc_knowledge','movement','resume_recall'}
        for party,sc in plan.items():
            if a.phase=='prepare':
                require(set(sc)=={'bios'} and set(sc['bios'])==set(accounts),'Preparation requires two biographies only')
            else:
                require(set(sc)=={'scenes'},'Play phase requires scenes only')
                if a.long:
                    validate_long_scenes(sc['scenes'])
                else:
                    names=[x['name'] for x in sc['scenes']]
                # Optional establishment scenes may be interposed before recall.
                    require(required_scenes<=set(names) and len(names)==len(set(names)) and names[-1]=='resume_recall','All six scene families required; resume last')
                    require(all(x['who'] in accounts and x['kind'] in {'scene','private_question'} and x['expression'] in {'roleplay_utterance','declared_intent','table_talk'} and isinstance(x['text'],str) and x['text'].strip() and x.get('expectedFacts') for x in sc['scenes']),'Scenes must be grounded in explicit expected facts')
            funding=call('owner',prefix(party)+'/financing')
            grant=next((g for g in funding['grants'] if g['id']==m['parties'][party]),None)
            require(grant and grant['state']=='active' and grant['models']==[m['model']] and grant['modes']==[m['serviceTier']] and set(grant['roles'])==set(m['roles']) and not funding.get('sharePools'),'Exact exclusive role grant required')
            require(set(funding['selection'])==set(m['roles']) and all(v=={'grantId':grant['id'],'model':m['model'],'mode':m['serviceTier']} for v in funding['selection'].values()),'Funding selections mismatch')
            st=native(party)
            require(len(st['actors']['humans'])==2 and st['config']['campaignMode']=='campaign','Two-player campaign required')
            if a.phase=='prepare':
                require(st['lobby']['phase']=='character_build' and not (st.get('worldPrep') or {}).get('acceptedScenario'),'Fresh unprepared party required')
            else:
                accepted=prior_preparation['parties'][party]
                require(st['sessionId']==accepted['native'] and st['lobby']['phase']=='ready_check'
                        and st['asyncPreparation']['status']=='done'
                        and st['worldPrep']['worldContentFingerprint']==accepted['fingerprint']
                        and st['worldPrep'].get('acceptedScenario'),'Preparation changed; stop')
            worlds.add(st['content']['world']['id'])
        require(len(worlds)==2,'Distinct worlds required')
        out.mkdir(mode=0o700)
        accepted_parties={}
        for i,(party,sc) in enumerate(plan.items(),1):
            pb=prefix(party);ctx={who:context(who,party) for who in accounts}
            require(len({x['actor'] for x in ctx.values()})==2,'Distinct seats required')
            if a.phase=='prepare':
                for who,x in ctx.items():
                    call(who,ep(x)+'/lobby/bio','POST',{'seatId':x['seat'],'bio':sc['bios'][who]})
                    call(who,ep(x)+'/lobby/ready','POST',{'seatId':x['seat'],'ready':True})
                for tick in range(24):
                    before={r['id'] for r in safe_ledger()}
                    progress=call('owner',pb+'/prepare','POST',{},command=uuid.uuid4().hex)
                    prove_attempts(party,before)
                    if progress['status']=='done':break
                    require(not progress.get('failedCount'),'Preparation failed; no automatic retry')
                else:raise RuntimeError('Preparation not complete')
                prepared=native(party)
                prep_rows=[r for r in safe_ledger() if r['party']==party]
                # Validation probe alone is not evidence that a generator ran.
                generation_tasks={}
                for r in prep_rows:
                    request=json.loads(r['payload']).get('request') or {}
                    for message in request.get('messages',[]):
                        if message.get('role')!='user':continue
                        try:data=json.loads(message.get('content',''))
                        except (ValueError,TypeError):continue
                        if isinstance(data,dict) and data.get('task'):
                            generation_tasks[r['phase']]=data['task']
                require({'world_foundry','scenario_plan','npc_and_cast','opening_frame'}<=set(generation_tasks)
                        and any(r['phase']=='creative_critique' for r in prep_rows),
                        'Preparation lacks real generation evidence (probe excluded)')
                require((prepared.get('worldPrep') or {}).get('acceptedScenario'),'No accepted scenario')
                capture(f'{i}-preparation',{'party':party,'state':prepared,'attempts':prep_rows})
                accepted_parties[party]={'native':prepared['sessionId'],'fingerprint':prepared['worldPrep']['worldContentFingerprint']}
                continue
            call('owner',pb+'/launch','POST',{},command=uuid.uuid4().hex)
            for scene in sc['scenes']:
                if a.confirm_each:
                    require(input('Exécuter '+scene['name']+' ? [oui] ').strip()=='oui','Arrêt explicite opérateur')
                if (a.long and scene.get('restoreBefore')) or (not a.long and scene['name']=='resume_recall'):
                    before=native(party)
                    save=call('owner',pb+'/save','POST',{'commandId':uuid.uuid4().hex})
                    receipt=call('owner',pb+'/restore','POST',{'saveId':save['id'],'commandId':uuid.uuid4().hex})
                    ctx={who:context(who,party) for who in accounts}
                    require(ctx['owner']['native']==receipt['native'] and receipt['native']!=before['sessionId'],'Restore did not fork')
                    resumed=native(party)
                    require(resumed['history']==before['history'] and resumed['worldPrep']['worldContentFingerprint']==before['worldPrep']['worldContentFingerprint'],'Restore changed canon/history')
                    capture(f'{i}-restore-'+scene['name'],{'before':before,'after':resumed,'receipt':receipt})
                who=scene['who'];x=ctx[who];state_before=native(party)
                v=call(who,ep(x)+'/view')
                other='player' if who=='owner' else 'owner'
                if a.long and scene['kind']=='private_question':
                    other_view=call(other,ep(ctx[other])+'/view')
                    require(scene['privateMarker'] not in json.dumps(other_view,ensure_ascii=False),'Private marker must be fresh')
                prior={r['id'] for r in safe_ledger()}
                ident=uuid.uuid4().hex
                # Persist command identity before any write. No implicit resend.
                capture(f'{i}-{scene["name"]}-intent',{'id':ident,'scene':scene,'native':x['native'],'revision':v['authority']['revision']})
                if a.long and scene['kind']=='roll':
                    pending=[r for r in v.get('view',{}).get('pendingRollRequests',[])
                             if r.get('actorId')==x['actor'] and (scene['rollId']=='sole_pending' or r.get('id')==scene['rollId'])]
                    require(len(pending)==1,'Exactly one authorized pending die required')
                    row=pending[0]
                    result=call(who,ep(x)+'/roll','POST',{'actorId':x['actor'],'requestId':row['id'],'formula':row['formula']},
                                command=ident,revision=v['authority']['revision'])
                    attempts=prove_attempts(party,prior,ident)
                else:
                    payload={'expressionMode':scene['expression'],'expressionClass':'auto'} if scene['kind']=='scene' else {}
                    if a.long and scene.get('targetActorId'):
                        payload['addressedToActorId']=scene['targetActorId']
                    deposit=call(who,pb+'/contributions','POST',{'id':ident,'native':x['native'],'actorId':x['actor'],
                        'type':scene['kind'],'text':scene['text'],'revision':v['authority']['revision'],
                        'payload':payload,'audience':'table' if scene['kind']=='scene' else 'private_self'},status=201)
                    require(deposit['id']==ident,'Contribution identity mismatch')
                    deadline=time.monotonic()+650
                    while time.monotonic()<deadline:
                        result=call(who,pb+'/contributions/'+ident)
                        if result['status']=='done':break
                        require(result['status'] in {'received','waiting','dispatching'},'Contribution not confirmed; no resend')
                        if a.long and result['status']=='waiting':
                            raise RuntimeError('Contribution waiting: inspect receipt and resolve explicitly; no resend')
                        time.sleep(1)
                    else:raise RuntimeError('Contribution timeout; no resend')
                    attempts=prove_attempts(party,prior,result['nativeCommandId'])
                state_after=native(party)
                capture(f'{i}-{scene["name"]}',{'scene':scene,'receipt':result,'before':state_before,'after':state_after,'attempts':attempts,'semanticVerdict':'unreviewed'})
                if a.long:
                    verified={**result,'actorId':x['actor']}
                    if any(c['type']=='pending_roll' for c in scene.get('checks') or []):
                        fresh_view=call(who,ep(x)+'/view')
                        verified['qualificationPendingRoll']=any(
                            r.get('actorId')==x['actor'] for r in fresh_view.get('view',{}).get('pendingRollRequests',[]))
                    proof=verify_step(scene,attempts,state_before,state_after,verified)
                    if scene['kind']=='private_question':
                        denied=clients[other].get('/api/beta'+pb+'/contributions/'+ident)
                        require(denied.status_code==404,'Other seat could read private contribution')
                        other_view=call(other,ep(ctx[other])+'/view')
                        require(scene['privateMarker'] not in json.dumps(other_view,ensure_ascii=False),'Private marker leaked to other seat')
                        proof['crossSeatPrivateDenied']=True
                    capture(f'{i}-{scene["name"]}-mechanical',proof)
                else:
                    require(attempts,'No actual provider call for this scene; unqualified')
            print('Mechanical evidence captured for party',i,flush=True)
        if a.phase=='prepare':
            capture('prepared-summary',{'sha':sha,'mandateDigest':digest,'parties':accepted_parties,
                    'attemptIds':[r['id'] for r in safe_ledger()],'verdict':'prepared_only'})
        else:
            capture('summary',{'sha':sha,'mandateDigest':digest,'attempts':safe_ledger(),'verdict':'semantic_review_required'})
    finally:
        # Never silently change, broaden, or revoke user-owned financing here.
        # The operator must stop isolated producers and revoke temporary grants.
        if out.exists() and not (out/'final-ledger.json').exists():
            capture('final-ledger',{'attempts':rows(),'verdict':'unqualified_until_review'})
        for c in clients.values():c.close()

if __name__=='__main__':main()
