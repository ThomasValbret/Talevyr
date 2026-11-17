"""Read-only whitelisted historical ledger comparison; never reads a credential."""
import json,sqlite3
from pathlib import Path
root=Path(__file__).resolve().parents[1]
previous=json.loads((root/'qa/artifacts/vps/lot17/critical-record.json').read_text())
fields=['id','phase','status','started','ended','cost_nusd','bound_nusd','party','native','command']
with sqlite3.connect('file:/var/lib/talevyr-lot17/stage/control/finance.sqlite?mode=ro',uri=True) as c:
 c.row_factory=sqlite3.Row
 rows=[dict(r) for r in c.execute("SELECT a.id,a.phase,a.status,a.started,a.ended,f.cost_nusd,f.bound_nusd,f.party,f.native,f.command,coalesce(json_extract(a.payload,'$.simulation'),0) AS simulation FROM attempts a JOIN financial_context f ON f.attempt=a.id ORDER BY a.started")]
expected=[{k:a[k] for k in fields}|{'simulation':int(a['simulation'])}for a in previous['attempts']]
assert rows==expected,'Stop and diagnose historical change; do not repair or reset counters'
proof={'historicalAttemptsExact':len(rows),'realAttemptsPreserved':previous['realAttempts'],'simulationAttemptsPreserved':previous['simulatedAttempts'],'knownEstimatedNusd':previous['knownEstimatedNusd'],'unknownReservedNusd':previous['heldUnknownNusd'],'unknownAttempts':previous['unknownAttempts'],'G2Retried':False,'newProviderCallsByThisCheck':0,'credentialRead':False}
ordinary=json.loads((root/'qa/artifacts/vps/ordinary-preparation/cost-closure.json').read_text())
with sqlite3.connect('file:/var/lib/talevyr-ordinary-preparation/stage/control/finance.sqlite?mode=ro',uri=True)as c:
 c.row_factory=sqlite3.Row
 old_rows=[dict(r)for r in c.execute("SELECT a.status,coalesce(json_extract(a.payload,'$.simulation'),0)AS simulation,f.cost_nusd,f.bound_nusd FROM attempts a JOIN financial_context f ON f.attempt=a.id")]
 old_grants=c.execute("SELECT state,count(*) FROM grants GROUP BY state").fetchall()
 observed={'completedMarkedSimulations':sum(r['simulation']for r in old_rows),'uncertainSyntheticProbePreserved':sum(r['status']=='uncertain'for r in old_rows),'testEstimatedKnownNusd':sum(r['cost_nusd']or 0 for r in old_rows),'testUnknownReservationsNusd':sum(r['bound_nusd']for r in old_rows if r['cost_nusd'] is None)}
 assert all(observed[k]==ordinary[k]for k in observed),'Historical ordinary SIM outcome changed; do not reset it'
 assert all(row[0]=='revoked'for row in old_grants)
 proof['ordinarySimulationPreserved']=observed|{'grantsStillRevoked':True,'readOnly':True}
(root/'qa/artifacts/vps/faithful-intentions/history-preservation.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
