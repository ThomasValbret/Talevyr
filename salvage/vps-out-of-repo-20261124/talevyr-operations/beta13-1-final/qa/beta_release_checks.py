"""Final beta on public HTTPS, existing synthetic fixtures; no external inference.
Run as host administrator from qualified source. Private credentials never printed.
"""
exec(open('qa/beta_live_recipe.py').read().split("if not (R/'qa/context.json').exists():")[0])
from beta import store as s
import sqlite3,hashlib
BASE=ORIGIN # All checks below use normal public DNS and TLS.
for key,creds in credentials.items():
    clients[key].headers.pop('Cookie',None)
    r=clients[key].post(BASE+'/api/beta/login',json={'name':creds['name'],'password':creds['password']},headers={'Origin':ORIGIN});assert r.status_code==200;csrf[key]=r.json()['csrf']
with s.db() as c:
    party=dict(c.execute("SELECT * FROM parties WHERE request_id='qa13-durable-creation'").fetchone())
sp=party['space'];pb='/spaces/'+sp+'/parties/'+party['id'];database=s.SPACES_ROOT/sp/'data/game.sqlite'
# Repair only the pre-delivery fixture lineage, which predates the cost fix.
# No historical campaign is assigned, no attempt or amount copied/reallocated.
with sqlite3.connect(database) as c:
    sources=[row[0] for row in c.execute('SELECT id,workspace_state FROM sessions') if json.loads(row[1] or '{}').get('meta',{}).get('betaContext',{}).get('party')==party['id']]
with s.db() as c:c.executemany('INSERT OR IGNORE INTO party_sources VALUES (?,?)',[(party['id'],sid) for sid in sources])
engine=pb+'/engine/api/play/sessions/'+party['native']
# Previously revoked membership is restored explicitly by the organizer, never by fiction.
call('a','/spaces/'+sp+'/members','PUT',{'user':credentials['c']['id'],'role':'player','active':True})
def toggle(value):
    revision=call('a',engine+'/view')['authority']['revision']
    return call('a',engine+'/ai-cost-sharing','PATCH',{'enabled':value},extra={'X-Command-Id':'release-sharing-'+uuid.uuid4().hex,'X-Expected-Revision':str(revision)})
toggle(True)
seen={}
for view in ['overview','roles','models','journal','export.json']:
    d=call('c',engine+'/ai-costs/'+view);assert d['summary']['estimated_subtotal']==.001 and d['summary']['attempts']==1
    assert d['rows'][0]['simulation'] and d['canManage'] is False
    assert 'privatePrompt' not in json.dumps(d) and 'regie_href' not in json.dumps(d)
    seen[view]=d['summary']
ident=d['rows'][0]['attempt_id'];call('c',engine+'/ai-costs/attempts/'+ident)
call('b',pb,expected=403);call('a',pb+'/audit',expected=403);call('c',pb+'/audit',expected=403)
saved=call('a',pb+'/save','POST',{'commandId':'release-lineage-save-'+uuid.uuid4().hex})
toggle(False)
call('a',pb+'/restore','POST',{'saveId':saved['id']})
with s.db() as c:party=dict(c.execute('SELECT * FROM parties WHERE id=?',(party['id'],)).fetchone())
engine=pb+'/engine/api/play/sessions/'+party['native']
d=call('a',engine+'/ai-costs/overview');assert d['summary']['estimated_subtotal']==.001 and d['summary']['attempts']==1 and not d['sharingEnabled']
for view in ['overview','roles','models','journal','export.json','attempts/'+ident]:call('c',engine+'/ai-costs/'+view,expected=403)
r=clients['c'].get(BASE+'/costs',params={'space':sp,'party':party['id']});assert r.status_code==403
# Pure cost reads: neither fiction revision nor canonical workspace bytes change.
with sqlite3.connect(database) as c:before=c.execute('SELECT revision,workspace_state FROM sessions WHERE id=?',(party['native'],)).fetchone()
for view in ['overview','roles','models','journal','export.json']:call('a',engine+'/ai-costs/'+view)
with sqlite3.connect(database) as c:after=c.execute('SELECT revision,workspace_state FROM sessions WHERE id=?',(party['native'],)).fetchone()
assert before==after
call('a','/spaces/'+sp+'/members','PUT',{'user':credentials['c']['id'],'role':'player','active':False})
call('a',pb+'/restore','POST',{'saveId':saved['id']})
call('c',pb,expected=403)
# Actual replacement again, retaining nonzero explicit simulated accounting.
subprocess.run([sys.executable,'-m','beta.controller',sp,'--replace'],check=True,capture_output=True)
with s.db() as c:party=dict(c.execute('SELECT * FROM parties WHERE id=?',(party['id'],)).fetchone())
engine=pb+'/engine/api/play/sessions/'+party['native'];assert call('a',engine+'/ai-costs/overview')['summary']['estimated_subtotal']==.001
identity=json.loads((s.SPACES_ROOT/sp/'data/identity.json').read_text());expected=hashlib.sha256((Path.cwd()/'branch_demo/engine.py').read_bytes()).hexdigest();assert identity['engineSha256']==expected
assert identity['sha']==os.environ['TALEVYR_APP_SHA']
for path in ['/api/play/bootstrap','/api/play/admin/configure','/api/play/admin/delegate','/api/play/sessions/x/authorize-manager']:
    r=clients['a'].post(BASE+path,json={},headers={'Origin':ORIGIN});assert r.status_code==404
# No live provider attempt in the new spaces: the only cost point is the explicit fixture.
counts={}
for folder in s.SPACES_ROOT.glob('*/data'):
    with sqlite3.connect(folder/'diagnostics.sqlite') as c:
        rows=c.execute('SELECT payload FROM attempts').fetchall();assert all(json.loads(row[0]).get('simulation') for row in rows);counts[folder.parent.name]=len(rows)
proof={'publicHttps':True,'sha':identity['sha'],'costViewsSameSummary':seen,'costAfterRestore':.001,'attemptsAfterRestore':1,'sharingRevocationAfterRestore':True,'membershipRevocationAfterRestore':403,'costReadsDoNotChangeFiction':True,'containerReplacementRetainsCost':True,'actualEngineModuleHashMatchesSource':True,'legacyDirectRoutes':404,'outsider':403,'organizerNarrative':403,'diagnosticAttemptsBySpace':counts,'allAttemptsExplicitSimulations':True,'paidProviderCalls':0}
(R/'qa/release-proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
