"""Expurgated critic record, read-only from own stage captures and authoritative ledger.
No request, secret, cookie, code or participant credential is exported.
"""
import json,hashlib,sqlite3,statistics
from pathlib import Path
R=Path('/var/lib/talevyr-lot17/stage/control');OUT=Path(__file__).resolve().parents[1]/'qa/artifacts/vps/lot17'
cfg=json.loads((R/'recipe.json').read_text())
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
captures=[]
for name in cfg['captures']:
 p=Path(name);x=json.loads(p.read_text());state=x['canonical']['state']
 captures.append({'name':p.stem,'utc':x['utc'],'sha':x['sha'],'revision':x['canonical']['revision'],'stateHash':digest(state),'identityBiographyHash':digest([{k:a.get(k)for k in ['id','name','biography','characterBuild']}for a in state['actors']['humans']]),'actors':[{k:a.get(k)for k in ['id','name','currentLocation']}for a in state['actors']['humans']],'playerLocations':{who:v.get('view',{}).get('locations')for who,v in x['views'].items()},'clock':state.get('worldContinuityRuntime',{}).get('clock'),'canonicalFamilies':{k:len(v)for k,v in state.get('canonicalConsequenceLedger',{}).get('byFamily',{}).items()},'historyEntries':len(state.get('history',[])),'ledger':{k:x['ledger'][k]for k in ['count','knownNusd','reservedNusd','unknown']}})
with sqlite3.connect('file:'+str(R/'finance.sqlite')+'?mode=ro',uri=True)as c:
 c.row_factory=sqlite3.Row;attempts=[]
 for rr in c.execute('SELECT a.*,f.cost_nusd,f.bound_nusd,f.party,f.native,f.command FROM attempts a JOIN financial_context f ON f.attempt=a.id ORDER BY a.started'):
  a=dict(rr);p=json.loads(a['payload']);request=p.get('request')or{};response=p.get('response')or{};simulation=bool(p.get('simulation'))
  attempts.append({k:a[k]for k in ['id','phase','status','started','ended','cost_nusd','bound_nusd','party','native','command']}|{'simulation':simulation,'requestedModel':request.get('model'),'requestedMode':request.get('service_tier','default'),'servedModel':response.get('model'),'servedMode':response.get('service_tier'),'usage':p.get('usage')or response.get('usage'),'pricingDate':p.get('pricingDate')})
rows=[]
for row in cfg['contributions']:
 result=row.get('result')or{};rows.append({k:row.get(k)for k in ['id','who','text','episode','native','kind','depositedUtc','ackSeconds','resultSeconds']}|{'status':result.get('status'),'reason':result.get('reason'),'nativeCommand':result.get('commandId'),'supersedes':result.get('supersedes'),'verdict':('intervention requise, intention adaptée explicitement' if row['id']==cfg.get('stale17',{}).get('id') else 'à reprendre' if row['id'] in ['lot17-117118f2b574462f9bef32c5388709a0','lot17-f4c0894207774f7e819259b4d6072c03','lot17-0e00951014fa4c7abf4be0284782e2cc','lot17-b5374e9ede5e407d8a856a8e84904f25'] else 'utilisable dans ce parcours; conséquence structurée non systématiquement attestée')})
proof={'appCandidate':json.loads((R.parent/'approved-image.json').read_text())['sha'],'campaign':cfg['party'],'source':'Codex pilots from their authorized views only; critic never injected','contributions':rows,'humanTextInputsNotInInbox':2,'restarts':cfg.get('restarts'),'saves':cfg.get('saves'),'captures':captures,'attempts':attempts,'knownEstimatedNusd':sum(a['cost_nusd']or 0 for a in attempts),'heldUnknownNusd':sum(a['bound_nusd']for a in attempts if a['cost_nusd']is None),'unknownAttempts':sum(a['cost_nusd']is None for a in attempts),'realAttempts':sum(not a['simulation']for a in attempts),'simulatedAttempts':sum(a['simulation']for a in attempts),'completeLongMemoryClaim':False,'historicalCampaignRetconned':False}
(OUT/'critical-record.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2));print(json.dumps({k:proof[k]for k in ['campaign','knownEstimatedNusd','heldUnknownNusd','unknownAttempts','realAttempts','simulatedAttempts']}))
