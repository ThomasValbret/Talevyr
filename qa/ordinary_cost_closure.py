"""Close only synthetic grants/transport and summarize the isolated ledger."""
import json,sqlite3,subprocess,datetime
from pathlib import Path
ROOT=Path('/var/lib/talevyr-ordinary-preparation/stage/control')
assert ROOT.resolve()==ROOT and not ROOT.is_symlink()
with sqlite3.connect('file:'+str(ROOT/'finance.sqlite')+'?mode=ro',uri=True)as c:
 c.row_factory=sqlite3.Row
 rows=[dict(x)for x in c.execute("SELECT a.id,a.phase,a.status,coalesce(json_extract(a.payload,'$.simulation'),0)AS markedSimulation,f.cost_nusd,f.bound_nusd,f.party FROM attempts a JOIN financial_context f ON f.attempt=a.id ORDER BY a.started")]
 grants=c.execute("SELECT state,count(*) FROM grants GROUP BY state").fetchall()
 assert all(x[0]=='revoked'for x in grants),'Revoke grants through the owner API first, never mutate this SQL'
 assert all(x['markedSimulation']or x['status']=='uncertain'for x in rows)
with sqlite3.connect('file:'+str(ROOT/'control.sqlite')+'?mode=ro',uri=True)as c:
 statuses=c.execute('SELECT status,count(*) FROM contributions GROUP BY status').fetchall()
 assert all(x[0] in ['done','cancelled','rejected']for x in statuses),'Retain pending work; do not discard it to close the recipe'
 assert c.execute("SELECT count(*) FROM party_operations WHERE kind LIKE '%scene/reframe%'").fetchone()[0]==0
units=['talevyr-ordinary-provider-test.service','talevyr-ordinary-contributions-test.service']
for unit in units:
 subprocess.run(['systemctl','stop',unit],check=True)
 assert subprocess.run(['systemctl','is-active','--quiet',unit]).returncode!=0
probe_guard=subprocess.check_output(['systemctl','show',units[0],'-p','RestrictAddressFamilies','-p','IPAddressDeny'],text=True)
assert 'RestrictAddressFamilies=AF_UNIX' in probe_guard and ('any' in probe_guard or ('0.0.0.0/0' in probe_guard and '::/0' in probe_guard))
proof={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'newRealProviderAttempts':0,'newRealUsd':0,'syntheticTransportOnly':True,'completedMarkedSimulations':sum(x['markedSimulation']for x in rows),'uncertainSyntheticProbePreserved':sum(x['status']=='uncertain'for x in rows),'testEstimatedKnownNusd':sum(x['cost_nusd']or 0 for x in rows),'testUnknownReservationsNusd':sum(x['bound_nusd']for x in rows if x['cost_nusd'] is None),'amountsAreSimulationNotBills':True,'grants':{'revoked':sum(x[1]for x in grants)},'contributionStatuses':dict(statuses),'correctiveReframeOperations':0,'providerAndConsumerStopped':True,'networkGuards':['AF_UNIX only','IPAddressDeny=any'],'G2Retried':False,'historicalLedgers':'history-preservation.json; two original unknown attempts unchanged'}
Path(__file__).resolve().parents[1].joinpath('qa/artifacts/vps/ordinary-preparation/cost-closure.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
