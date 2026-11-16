"""Explicit synthetic public-handler checks; resumes existing QA, zero paid calls.
Run from the tested release with the protected QA credentials already provisioned.
No secrets are printed or exported. Replacing a container is root-only and scoped.
"""
exec(open('qa/beta_live_recipe.py').read().split("if not (R/'qa/context.json').exists():")[0])
from beta import store as s
if (R/'qa/final-api-proof.json').exists() and '--repeat-fixture' not in sys.argv:
    print((R/'qa/final-api-proof.json').read_text());sys.exit(0)
import sqlite3,hashlib
x=json.loads((R/'qa/context.json').read_text());a=x['a'];b=x['b'];sp=a['space'];base='/spaces/'+sp
# Stable preparation identity, repeated request and a lost response after durable engine creation.
body={'name':'RECETTE SYNTHÉTIQUE partage et reprise','requestId':'qa13-durable-creation','humanPlayers':2,'settingGenre':'fantasy'}
p=call('a',base+'/parties','POST',body);party=p['id'];pb=base+'/parties/'+party
with s.db() as c:
    before=dict(c.execute('SELECT * FROM parties WHERE id=?',(party,)).fetchone())
# Reproduce the response-loss boundary, without deleting any game/capability.
with s.db() as c:c.execute("UPDATE parties SET native='',op='',status='creating' WHERE id=?",(party,))
again=call('a',base+'/parties','POST',{**body,'settingGenre':'science_fiction','name':'should not overwrite'})
assert again['id']==party
with s.db() as c:
    after=dict(c.execute('SELECT * FROM parties WHERE id=?',(party,)).fetchone());assert after['native']==before['native'];assert after['name']==before['name']
# Join by the portal and provision a second legitimate player, without a native operator token in a browser.
call('a',base+'/members','PUT',{'user':credentials['c']['id'],'role':'player','active':True})
call('a',pb+'/participants','PUT',{'user':credentials['c']['id'],'active':True})
for who in ['a','c']:
    response=clients[who].get(BASE+'/play',params={'space':sp,'party':party});assert response.status_code==200
engine=pb+'/engine/api/play/sessions/'+after['native']
views={who:call(who,engine+'/view') for who in ['a','c']}
actor={who:views[who]['view']['actorId'] for who in views};assert actor['a']!=actor['c']
call('c',engine+'/view?actorId='+actor['a'],expected=403)
call('b',pb,expected=403)
# Organization does not authorize narrative access, even via direct/export-like paths.
call('a',pb+'/audit',expected=403)
for path in ['/gm-regie','/slots','/debug','/authorize-manager']:
    call('a',engine+path,'POST' if path=='/authorize-manager' else 'GET',{} if path=='/authorize-manager' else None,expected=403)
# Simulated accounting event only, labelled by run/model. It is not an inference.
reg=s.SPACES_ROOT/sp/'data/diagnostics.sqlite';ident='a13a13a13a13a13a13a13a13a13a13a1'
payload={'provider':'simulation','pricingApplied':'Fixture de comptabilité, aucun transport ni tarif fournisseur réel.','request':{'provider':'fixture','model':'SIMULATION-NO-TRANSPORT'},'response':{'model':'SIMULATION-NO-TRANSPORT','service_tier':'simulation'},'usage':{'prompt_tokens':10,'completion_tokens':2},'pricingDate':'2026-11-16','simulation':True,'privatePrompt':'PRIVATE_DIAGNOSTIC_MARKER'}
with sqlite3.connect(reg) as c:c.execute('INSERT OR IGNORE INTO attempts(id,run,step,sid,phase,status,bound,cost,started,ended,payload) VALUES (?,?,?,?,?,?,?,?,?,?,?)',(ident,'SIMULATION-p13-accounting','fixture',after['native'],'gm_presenter','completed',.002,.001,'2026-11-16T18:00:00+00:00','2026-11-16T18:00:01+00:00',json.dumps(payload)))
def toggle(value):
    revision=call('a',engine+'/view')['authority']['revision'];return call('a',engine+'/ai-cost-sharing','PATCH',{'enabled':value},extra={'X-Command-Id':'qa13-sharing-'+uuid.uuid4().hex,'X-Expected-Revision':str(revision)})
toggle(False)
for route in ['overview','roles','models','journal','export.json','attempts/'+ident]:call('c',engine+'/ai-costs/'+route,expected=403)
toggle(True)
for route in ['overview','roles','models','journal','export.json','attempts/'+ident]:
    d=call('c',engine+'/ai-costs/'+route);assert 'PRIVATE_DIAGNOSTIC_MARKER' not in json.dumps(d)
assert call('a',engine+'/ai-costs/overview')['summary']['estimated_subtotal']==.001
# Save with sharing enabled, revoke it, then restore the earlier fiction.
saved=call('a',pb+'/save','POST',{'commandId':'qa13-share-revoke-save'})
toggle(False)
call('a',pb+'/restore','POST',{'saveId':saved['id']})
with s.db() as c:current=dict(c.execute('SELECT * FROM parties WHERE id=?',(party,)).fetchone())
call('c',pb+'/engine/api/play/sessions/'+current['native']+'/ai-costs/export.json',expected=403)
# Preserve creations, preferences, accounts, history and nonzero simulated accounting through real replacement.
call('a','/preferences','PATCH',{'language':'fr'})
folder=s.SPACES_ROOT/sp/'data/library';folder.mkdir(parents=True,exist_ok=True);creation=folder/'qa13-personal-creation.json';creation.write_text(json.dumps({'title':'Création synthétique persistante','sharedDevelopment':True}))
# Personal workshops are NOT exposed. This file is a preservation fixture, not a workshop claim.
original=call('a','/spaces/'+sp+'/parties/'+a['party']+'/engine/api/play/sessions/'+a['native']+'/view')
container='talevyr-beta-'+sp;old_id=subprocess.check_output(['docker','inspect',container,'--format','{{.Id}}'],text=True).strip()
subprocess.run([sys.executable,'-m','beta.controller',sp,'--replace'],check=True,capture_output=True)
new_id=subprocess.check_output(['docker','inspect',container,'--format','{{.Id}}'],text=True).strip();assert old_id!=new_id
resumed=call('a','/spaces/'+sp+'/parties/'+a['party']+'/engine/api/play/sessions/'+a['native']+'/view');assert resumed['state']['history']==original['state']['history']
assert creation.exists();assert json.loads(call('a','/me')['user']['preferences'])['language']=='fr'
with sqlite3.connect(reg) as c:assert c.execute('SELECT cost FROM attempts WHERE id=?',(ident,)).fetchone()[0]==.001
# A bridge-less direct connection is refused; engine has no host port/network route.
import httpx
with httpx.Client(transport=httpx.HTTPTransport(uds=str(s.SPACES_ROOT/sp/'run/engine.sock')),base_url='http://engine') as client:assert client.get('/healthz').status_code==403
info=json.loads(subprocess.check_output(['docker','inspect',container],text=True))[0];assert info['HostConfig']['NetworkMode']=='none';assert not info['NetworkSettings']['Ports']
# Secret scan of diagnostic payloads: compare actual private values, without printing them.
with s.db() as c:rows=c.execute('SELECT op,join_code FROM parties WHERE space=?',(sp,)).fetchall();caps=c.execute('SELECT cap FROM participants WHERE party IN (SELECT id FROM parties WHERE space=?)',(sp,)).fetchall()
with sqlite3.connect(reg) as c:text='\n'.join(v[0] for table in ['steps','snapshots','attempts'] for v in c.execute('SELECT payload FROM '+table))
for secret in [v['password'] for v in credentials.values()]+[v for row in rows for v in row]+[row[0] for row in caps]:
    if secret:assert secret not in text,'Secret captured in diagnostics'
assert 'beta' in text and a['party'] in text
proof={'creationRequestReplayedSameParty':party,'lostResponseRecoveredSameNative':before['native']==after['native'],'differentActors':True,'crossActor':403,'outsideSpace':403,'organizerNarrative':403,'costShareRevokeDetailsExports':True,'sharingNotRestoredByFiction':True,'realContainerIdsDiffer':old_id!=new_id,'historyAfterReplacementEqual':True,'preferencesPreserved':True,'creationFilePreserved':True,'simulatedCostPreserved':.001,'simulationExplicit':True,'directBackendNoBridge':403,'engineNetwork':'none; no published port','diagnosticSecretsAbsent':True,'accountSpacePartyCapture':True,'realProviderCalls':0}
(R/'qa/final-api-proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
