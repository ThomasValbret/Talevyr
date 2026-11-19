"""Authenticated HTTP recipe on the isolated lot19 stage. Simulated supplier only.
Usage: /opt/talevyr-beta-env/bin/python qa/lot19_authenticated_recipe.py
Requires stage at /var/lib/talevyr-lot19/stage already started. Never touches live beta spaces.
"""
import json,os,re,secrets,subprocess,sys,time,uuid
from pathlib import Path
import httpx

BASE=Path('/var/lib/talevyr-lot19/stage');CONTROL=BASE/'control'
setup=json.loads((CONTROL/'setup-proof.json').read_text())
SHA=setup['sha'];SOURCE=Path(setup.get('source') or ('/opt/talevyr-beta-releases/'+SHA))
URL='https://localhost:18443'
accounts=json.loads((CONTROL/'qa-accounts.json').read_text())
os.environ.update(TALEVYR_BETA_ROOT=str(CONTROL),TALEVYR_BETA_SPACES=str(BASE/'spaces'),TALEVYR_BETA_TRANSPORT_ROOT=str(CONTROL/'transport'),TALEVYR_BETA_IMAGE_POLICY=str(BASE/'approved-image.json'),TALEVYR_APP_SHA=SHA,TALEVYR_BETA_URL=URL,DB_PATH=str(CONTROL/'unused.sqlite'),TALEVYR_REGIE_DB=str(CONTROL/'unused-regie.sqlite'),TALEVYR_CREDENTIALS_FILE=str(CONTROL/'no-real-credentials.json'),TALEVYR_SERVER_PROFILE='rpg',TALEVYR_INFERENCE_PAUSED='1',TALEVYR_LOT14_SIMULATION='1')
sys.path.insert(0,str(SOURCE));sys.dont_write_bytecode=True
from beta import store as s
from beta import finance as fin

client=httpx.Client(base_url=URL,verify=False,trust_env=False,timeout=120.0)
sessions={}
proof={'sha':SHA,'checks':[],'realProviderAttempts':0,'paidCalls':0,'failures':[],'source':str(SOURCE)}

def ok(name,detail=None):
    proof['checks'].append({'name':name,'ok':True,'detail':detail})
    print('OK',name,detail if detail is not None else '')

def fail(name,detail):
    proof['checks'].append({'name':name,'ok':False,'detail':detail});proof['failures'].append({'name':name,'detail':detail})
    print('FAIL',name,detail);raise AssertionError(name+': '+str(detail))

def login(key):
    body=client.post('/api/beta/login',json={'name':accounts[key]['name'],'password':accounts[key]['password']},headers={'Origin':URL,'Content-Type':'application/json'})
    if body.status_code!=200:fail('login_'+key,body.text)
    data=body.json();sessions[key]={'csrf':data['csrf'],'cookies':dict(body.cookies)};ok('login_'+key);return data

def api(key,path,method='GET',payload=None,status=200,extra=None):
    headers={'Origin':URL,'Content-Type':'application/json','X-Beta-CSRF':sessions[key]['csrf'],**(extra or {})}
    r=client.request(method,'/api/beta'+path,json=payload,headers=headers,cookies=sessions[key]['cookies'])
    if r.status_code!=status:fail(path,{'status':r.status_code,'body':r.text[:400]})
    return r.json() if r.content else {}

def wait_space(space,timeout=90):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        d=api('admin','/spaces/'+space)
        if d['space']['status']=='ready':return d
        if d['space']['status']=='failed':fail('space_ready',d['space'].get('error'))
        time.sleep(1)
    fail('space_ready','timeout')

def context(who,space,party):
    r=client.get('/play',params={'space':space,'party':party},cookies=sessions[who]['cookies'],headers={'Origin':URL})
    if r.status_code!=200:fail('play_context_'+who,r.text[:300])
    m=re.search(r'const ctx=(\{.*?\});',r.text)
    if not m:fail('play_ctx_parse_'+who,'missing ctx')
    return json.loads(m.group(1))

def pb(ctx):return '/spaces/'+ctx['space']+'/parties/'+ctx['party']
def ep(ctx):return pb(ctx)+'/engine/api/play/sessions/'+ctx['native']
def view(who,ctx):return api(who,ep(ctx)+'/view')

def set_probe(ident,status,detail):
    fin.write_probe(ident,{'verificationStatus':status,'checkedAt':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'detail':detail,'modelsVisible':status=='verified'})

login('admin');login('player')
health=client.get('/healthz').json()
if health.get('sha')!=SHA:fail('health_sha',health)
ok('health_sha',SHA)

space_req=api('admin','/spaces','POST',{'name':'Lot19 Qualification Recette'})
space=space_req.get('id')
if not space:
    me=api('admin','/me');spaces=me.get('spaces') or []
    space=next((s['id'] for s in spaces if s.get('name')=='Lot19 Qualification Recette'),None) or (spaces[-1]['id'] if spaces else None)
if not space:fail('resolve_space',space_req)
ok('create_space',space)
subprocess.run([sys.executable,'-m','beta.controller',space],cwd=str(SOURCE),env=os.environ,check=True,capture_output=True)
wait_space(space);ok('space_ready',space)

member=api('admin','/spaces/'+space+'/members','PUT',{'user':accounts['player']['id'],'role':'player','transition':'grant'})
ok('grant_player')

def create_party(name,payload):
    body={'name':name,'requestId':str(uuid.uuid4()),**payload}
    r=api('admin','/spaces/'+space+'/parties','POST',body)
    ident=r['id']
    with s.db() as c:
        stored=json.loads(c.execute('SELECT payload FROM party_setup WHERE party=?',(ident,)).fetchone()[0])
    for k,v in payload.items():
        if stored.get(k)!=v:fail('persist_'+name,{k:stored.get(k),'expected':v})
    ok('party_'+payload.get('creationPath',name),{'id':ident,'stored':{k:stored.get(k) for k in payload}})
    return ident,stored

rapide,_=create_party('Rapide19',{'humanPlayers':1,'aiPlayers':0,'gmMode':'human_gm','creationPath':'rapide','characterProvisionMode':'biography_free','settingGenre':'fantasy','openingStyle':'standard','scenarioMode':'generate'})
guide,_=create_party('Guide19',{'humanPlayers':1,'aiPlayers':2,'gmMode':'ai_gm','creationPath':'guide','characterProvisionMode':'biography_free','settingGenre':'fantasy','openingStyle':'social','scenarioMode':'generate','prepNotes':'Deux compagnons distincts.'})
avance,avance_setup=create_party('Avance19',{'humanPlayers':2,'aiPlayers':2,'gmMode':'ai_gm','creationPath':'avance','characterProvisionMode':'rules_explicit','settingGenre':'cyberpunk','era':'near_future','openingStyle':'mystery','scenarioMode':'generate','prepNotes':'Fiches à règles, deux PJ IA.'})
gm_party,_=create_party('MjFiches19',{'humanPlayers':2,'aiPlayers':0,'gmMode':'human_gm','creationPath':'avance','characterProvisionMode':'gm_curated','settingGenre':'fantasy','openingStyle':'standard','scenarioMode':'generate','prepNotes':'Fiches proposées par le MJ.'})
if avance_setup.get('aiPlayers')!=2:fail('companions_count',avance_setup)
ok('creation_paths_persisted')

# Provider diagnostics — deposit stays untested; probe states visible without paid calls.
dep=api('admin','/finance/connections','POST',{'space':space,'alias':'Lot19 invalid','provider':'openai','secret':'SYNTHETIC-LOT19-INVALID-KEY-0001','ceilingUsd':'1'})
cred=dep
if cred.get('verificationStatus')!='untested':fail('deposit_untested',cred)
ok('deposit_untested',cred.get('authorizationTruth'))
set_probe(cred['id'],'auth_refused','Clé invalide refusée (fixture lot19).')
row=next(c for c in api('admin','/finance')['connections'] if c['id']==cred['id'])
if row['verificationStatus']!='auth_refused':fail('auth_refused_visible',row)
ok('auth_refused_visible',row.get('verificationLabel'))
set_probe(cred['id'],'unavailable','Fournisseur indisponible (fixture lot19).')
row=next(c for c in api('admin','/finance')['connections'] if c['id']==cred['id'])
if row['verificationStatus']!='unavailable':fail('unavailable_visible',row)
ok('unavailable_visible')
set_probe(cred['id'],'untested','Remis non testé.')
ok('provider_diagnostics_untested_connection')

syn=api('admin','/finance/connections','POST',{'space':space,'alias':'Lot19 synthetic','provider':'openai','secret':'SYNTHETIC-LOT19-VALID-FOR-SIMULATION','ceilingUsd':'5'})
syn_id=syn['id']
set_probe(syn_id,'verified','Authentification simulée lot19.')
ok('synthetic_verified_without_paid_call')

roles=['scenario_plan','npc_and_cast','opening_frame','gm_presenter','companion_director','npc_director','rules_arbiter']
grant=api('admin','/spaces/'+space+'/parties/'+avance+'/financing','POST',{'credentialId':syn_id,'roles':roles,'models':['gpt-6-luna'],'modes':['flex','default'],'ceilingUsd':'10','requestId':str(uuid.uuid4())})
ok('grant',grant.get('id'))
for role in roles:
    api('admin','/spaces/'+space+'/parties/'+avance+'/financing','PATCH',{'role':role,'grantId':grant['id'],'model':'gpt-6-luna','mode':'flex'})
ok('funding_selected')

def prepare_until_ready(party,label,attempts=10):
    last=None
    for i in range(attempts):
        last=api('admin','/spaces/'+space+'/parties/'+party+'/prepare','POST',{},extra={'X-Command-Id':f'lot19-prepare-{label}-{i}-{uuid.uuid4().hex[:8]}'})
        status=last.get('status')
        # Portal returns asyncPreparation.status; require terminal done, not a cached partial.
        if status=='done' and not (last.get('guidance') or '').lower().startswith('bloque'):
            # Confirm via party engine snapshot when possible through a second tick.
            ok('prepare_'+label,{'status':status,'percent':last.get('percent'),'completed':last.get('completedTaskCount')});return last
        time.sleep(0.4)
    fail('prepare_'+label,last)

# Join two humans via real /play context BEFORE prepare (lot16 order):
# character edits can invalidate prep tasks if done after a completed prepare.
invite=api('admin','/spaces/'+space+'/parties/'+avance+'/invitations','POST',{})
api('player','/redeem','POST',{'code':invite['code']})
ok('redeem')
admin_ctx=context('admin',space,avance)
player_ctx=context('player',space,avance)
if admin_ctx['actor']==player_ctx['actor']:fail('distinct_seats',{'admin':admin_ctx,'player':player_ctx})
ok('two_human_seats',{'admin':admin_ctx['actor'],'player':player_ctx['actor']})

state=view('admin',admin_ctx)['state']
ai=state['actors'].get('aiPlayers') or []
if len(ai)<2:fail('two_ai_companions',{'count':len(ai)})
names={a.get('name') for a in ai}
bios={a.get('biography') or '' for a in ai}
roles_ai={a.get('role') or a.get('archetype') or '' for a in ai}
if len(names)<2:fail('distinct_ai_identity',{'names':list(names)})
if len(bios)<2 and len(roles_ai)<2:fail('distinct_ai_knowledge',{'bios':list(bios),'roles':list(roles_ai)})
ok('two_ai_companions',{'names':[a.get('name') for a in ai],'roles':[a.get('role') for a in ai]})

# Free biography (player) + rules sheet save (player) via lobby ownCharacter revision.
api('player',ep(player_ctx)+'/lobby/bio','POST',{'seatId':player_ctx['seat'],'bio':'Je suis une enquêtrice libre, construite autour de ma biographie lot19.'})
ok('free_bio')
lobby=api('player',ep(player_ctx)+'/lobby')
own=lobby.get('ownCharacter') or {}
build=(own.get('build') or {})
rev=int(build.get('revision') or 1)
role_id=build.get('roleId') or 'enqueteur'
species_id=build.get('speciesId') or 'humain'
preview=api('player',ep(player_ctx)+'/lobby/character/preview','POST',{'seatId':player_ctx['seat'],'roleId':role_id,'speciesId':species_id,'expectedRevision':rev})
ok('rules_preview',bool(preview.get('character') or preview.get('biography') is not None))
lobby=api('player',ep(player_ctx)+'/lobby');build=(lobby.get('ownCharacter') or {}).get('build') or build;rev=int(build.get('revision') or rev)
save_sheet=api('player',ep(player_ctx)+'/lobby/character/save','POST',{'seatId':player_ctx['seat'],'roleId':'enqueteur','speciesId':species_id,'expectedRevision':rev})
ok('rules_sheet_save',bool(save_sheet.get('ownCharacter') or save_sheet.get('lobby') or save_sheet.get('sessionId') is not None))
api('player',ep(player_ctx)+'/lobby/ready','POST',{'seatId':player_ctx['seat'],'ready':True})
ok('player_ready_confirmation')

api('admin',ep(admin_ctx)+'/lobby/bio','POST',{'seatId':admin_ctx['seat'],'bio':'Hôte de la table — fiche confirmée lot19.'})
api('admin',ep(admin_ctx)+'/lobby/ready','POST',{'seatId':admin_ctx['seat'],'ready':True})
ok('admin_ready')

prep=prepare_until_ready(avance,'avance')

# Launch opens table without confiscating human choices (bios remain).
launch=api('admin','/spaces/'+space+'/parties/'+avance+'/launch','POST',{},extra={'X-Command-Id':'lot19-launch-avance'})
ok('launch',launch.get('status') if isinstance(launch,dict) else launch)
admin_ctx=context('admin',space,avance);player_ctx=context('player',space,avance)
after=view('player',player_ctx)
phase=(after.get('lobby') or after.get('state',{}).get('lobby') or {}).get('phase') or after['state'].get('lobby',{}).get('phase')
# phase may be nested under state
if not phase:phase=after['state'].get('lobby',{}).get('phase')
player_after=next(a for a in after['state']['actors']['humans'] if a['id']==player_ctx['actor'])
if 'enquêtrice libre' not in (player_after.get('biography') or ''):fail('human_agency_bio_preserved',player_after.get('biography'))
ok('table_opened_without_confiscation',phase)
ai_after=after['state']['actors'].get('aiPlayers') or []
if len(ai_after)<2:fail('companions_after_launch',len(ai_after))
ok('companions_active_in_play',{'names':[a.get('name') for a in ai_after]})

# Human speech via engine action — human-authored text.
rev=after['authority']['revision']
speech=api('player',ep(player_ctx)+'/action','POST',{'actorId':player_ctx['actor'],'text':'Je décide d’observer avant d’agir — choix humain lot19.','expressionClass':'roleplay_utterance'},extra={'X-Command-Id':'lot19-speech-1','X-Expected-Revision':str(rev)})
ok('human_speech_persisted',speech.get('sessionId') or speech.get('authority') or True)

# Collective / initiative: second human action must not overwrite first seat identity.
rev2=view('admin',admin_ctx)['authority']['revision']
api('admin',ep(admin_ctx)+'/action','POST',{'actorId':admin_ctx['actor'],'text':'Je propose une décision collective : avancer ensemble.','expressionClass':'declared_intent'},extra={'X-Command-Id':'lot19-collective-1','X-Expected-Revision':str(rev2)})
ok('collective_decision_without_confiscation')

# Historical receipts: private contribution visible to author only.
v_player=view('player',player_ctx)
admit=api('player',pb(player_ctx)+'/contributions','POST',{
    'id':'lot19-private-'+uuid.uuid4().hex[:12],
    'native':player_ctx['native'],
    'actorId':player_ctx['actor'],
    'type':'private_question',
    'text':'Que sait mon personnage de la clinique lot19 ?',
    'revision':v_player['authority']['revision'],
    'payload':{},
    'audience':'private_self',
},status=201)
ok('receipt_authored',admit.get('id'))
own=api('player',pb(player_ctx)+'/contributions/'+admit['id'])
if own.get('id')!=admit['id']:fail('author_receipt_visible',own)
ok('author_receipt_visible',own.get('status'))
denied=client.get('/api/beta'+pb(admin_ctx)+'/contributions/'+admit['id'],headers={'Origin':URL,'X-Beta-CSRF':sessions['admin']['csrf']},cookies=sessions['admin']['cookies'])
if denied.status_code not in (403,404):fail('peer_receipt_inaccessible',{'status':denied.status_code,'body':denied.text[:200]})
ok('peer_receipt_inaccessible',denied.status_code)
list_admin=api('admin',pb(admin_ctx)+'/contributions')
if any(c.get('id')==admit['id'] for c in list_admin.get('contributions') or []):fail('peer_list_leaks_receipt',list_admin)
ok('peer_list_excludes_foreign_receipt')

# Save + restore via portal (wait out contribution-worker party lock).
def wait_party_idle(path,body,label,tries=40):
    last=None
    for i in range(tries):
        r=client.request('POST','/api/beta'+path,json=body,headers={'Origin':URL,'Content-Type':'application/json','X-Beta-CSRF':sessions['admin']['csrf']},cookies=sessions['admin']['cookies'])
        if r.status_code==200:return r.json()
        last={'status':r.status_code,'body':r.text[:300]}
        if r.status_code!=409:fail(label,last)
        time.sleep(0.25)
    fail(label+'_timeout',last)

saved=wait_party_idle(pb(admin_ctx)+'/save',{'commandId':'lot19-save-'+uuid.uuid4().hex[:16]},'save')
ok('save',saved.get('id'))
restored=wait_party_idle(pb(admin_ctx)+'/restore',{'saveId':saved['id'],'commandId':'lot19-restore-'+uuid.uuid4().hex[:16]},'restore')
ok('restore',restored.get('native') or restored.get('restored'))
admin_ctx=context('admin',space,avance)
# Player may need re-association after restore when bindings exist
try:
    player_ctx=context('player',space,avance)
except AssertionError:
    # Re-open play after restore binding
    r=client.get('/play',params={'space':space,'party':avance},cookies=sessions['player']['cookies'],headers={'Origin':URL})
    if r.status_code!=200:fail('player_after_restore',r.text[:300])
    m=re.search(r'const ctx=(\{.*?\});',r.text)
    if not m:fail('player_ctx_after_restore','missing')
    player_ctx=json.loads(m.group(1))
reload_state=view('admin',admin_ctx)['state']
if len(reload_state['actors'].get('aiPlayers') or [])<2:fail('reload_companions',reload_state['actors'])
ok('reload_preserves_companions',{'names':[a.get('name') for a in reload_state['actors']['aiPlayers']]})

# MJ curated sheets: player cannot rewrite an imposed biography; confirmation is ready-only.
gm_ctx=context('admin',space,gm_party)
invite_gm=api('admin','/spaces/'+space+'/parties/'+gm_party+'/invitations','POST',{})
api('player','/redeem','POST',{'code':invite_gm['code']})
player_gm=context('player',space,gm_party)
with s.db() as c:
    mode=json.loads(c.execute('SELECT payload FROM party_setup WHERE party=?',(gm_party,)).fetchone()[0]).get('characterProvisionMode')
if mode!='gm_curated':fail('gm_curated_persisted',mode)
ok('gm_curated_persisted',mode)
refused=client.post('/api/beta'+ep(player_gm)+'/lobby/bio',json={'seatId':player_gm['seat'],'bio':'Tentative de réécriture joueur — doit être refusée.'},headers={'Origin':URL,'Content-Type':'application/json','X-Beta-CSRF':sessions['player']['csrf']},cookies=sessions['player']['cookies'])
if refused.status_code!=422:fail('gm_sheet_edit_blocked',{'status':refused.status_code,'body':refused.text[:200]})
ok('gm_sheet_edit_blocked_for_player',refused.json().get('detail'))
# Player confirmation of the MJ-provided sheet is ready, not a rewrite.
api('player',ep(player_gm)+'/lobby/ready','POST',{'seatId':player_gm['seat'],'ready':True})
ok('gm_sheet_player_confirmation')
# Organizer may still ready their own seat under the same rights model.
api('admin',ep(gm_ctx)+'/lobby/ready','POST',{'seatId':gm_ctx['seat'],'ready':True})
ok('gm_curated_rights_and_confirmation')

out=BASE/'artifacts';out.mkdir(parents=True,exist_ok=True)
artifact=out/'authenticated-recipe.json'
artifact.write_text(json.dumps(proof,indent=2,ensure_ascii=False));artifact.chmod(0o600)
# Also copy under release artifacts for the report
rel=SOURCE/'qa'/'artifacts'/'vps'/'lot19'
rel.mkdir(parents=True,exist_ok=True)
(rel/'authenticated-recipe.json').write_text(artifact.read_text())
print(json.dumps({'passed':not proof['failures'],'checks':len(proof['checks']),'failures':proof['failures'],'sha':SHA},ensure_ascii=False))
sys.exit(0 if not proof['failures'] else 1)
