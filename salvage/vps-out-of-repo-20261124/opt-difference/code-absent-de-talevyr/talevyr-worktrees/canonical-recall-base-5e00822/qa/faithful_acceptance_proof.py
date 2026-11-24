"""Read existing private QA evidence and write a compact, allowlisted public proof.
No app imports, network, sessions, database access or inference. Run after the
isolated faithful recipe; raw diagnostics and exports remain protected on VPS.
"""
import json,hashlib,shutil
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path('/var/lib/talevyr-faithful-intentions/stage/control')
OUT=Path(__file__).resolve().parent/'artifacts/vps/faithful-intentions'
def read(p):return json.loads((ROOT/p).read_text())
def snap(name):return read('captures/'+name+'.json')['canonical']
def fact(s):return s['canonicalConsequenceLedger']['records'].get('consequence.location_state.sluice-latch',{}).get('value')
def positions(s):return {a['id']:a.get('currentLocation')for a in s['actors']['humans']}
initial=snap('fresh-opening');partial=snap('after-concurrent-partial');full=snap('repaired-settled');restored=snap('after-normal-restore');cfg=read('recipe.json');old=read('cases/baseline-f377/outcome.json');exact=read('cases/baseline-f377/exact-outcome.json');index=read('regie-primary-index.json');concurrent=next(read(p.name)for p in reversed(sorted(ROOT.glob('browser-concurrent-*.json')))if 'results'in read(p.name));replay=read('replay-proof.json')
assert fact(initial)is None and fact(partial)['condition']=='partially_repaired'and fact(full)['condition']=='repaired'
assert partial['scene']['status']=='active'and full['scene']['status']=='resolved'
assert fact(full)==fact(restored)and positions(full)==positions(restored)
assert full['lastResolution']['progressDelta']==0 and full['lastResolution']['roll']is None
assert concurrent['bobDurableBeforeRelease']and replay['noCanonicalChange']and replay['noFinancialChange']
assert initial['meta']['openingPresenceProtocol']=='initial_positions_v1'
assert len(set(positions(initial).values()))==1 and None not in positions(initial).values()
rows=[]
for c in index['contributions']:
 rows.append({k:c.get(k)for k in ['id','actor','text','status','reason','native_command','interpretation','supersedes','superseded_by','received','dispatch_started','finished','native']})
exactproof=[]
for label,row in zip(['baseline-exact-preamble','baseline-exact-without-preamble'],exact['rows']):
 s=snap(label);exactproof.append({'text':row['text'],'id':row['id'],'status':row['result']['status'],'capturedArbitrationClass':s.get('lastArbitrationDecision',{}).get('expressionClass'),'capturedResolutionPhase':s.get('lastResolution',{}).get('phase'),'limitation':'Done is processing status, not supplier success; final baseline canonical capture includes unconfirmed_response. Existing material partial fact predates this exact pair.'})
proof={'generatedUtc':datetime.now(timezone.utc).isoformat(),'scope':'Synthetic provider only; actual browser input by Codex, not independent humans or external authenticated test','base':'dfc447325e6edc34c045ba2b62c132620dd550a2','gameplaySha':'3bfc237e9b144a4e9be861e7422023bc05c9f09d','regieServingSha':'24bf46593df1884f0dac2eae3ee0d2ae5383540c','party':cfg['party'],'space':cfg['space'],'baseline':old,'exactHistoricalBaseline':exactproof,'creation':{'normalBrowser':True,'preparation':'New synthetic plan/cast/opening at send_once only; accepted library world/rules deterministic','noOperatorScenarioRepair':True,'openingPresenceProtocol':initial['meta']['openingPresenceProtocol'],'positions':positions(initial)},'contributions':rows,'concurrency':{'bobDurableBeforeAliceRelease':True,'releaseUtc':concurrent['releaseUtc'],'receipts':[{'who':e['who'],'ackMs':e['ackMs'],'submittedUtc':e['submittedUtc'],'ackUtc':e['ackUtc'],'resultUtc':concurrent['results'][e['who']]['updatedAt'],'resultSeconds':concurrent['results'][e['who']]['updatedAt']-datetime.fromisoformat(e['submittedUtc'].replace('Z','+00:00')).timestamp()}for e in concurrent['events']],'limitation':'Controlled short supplier barrier, not real provider latency'},'material':{'reference':initial['scene']['preparedObjective']['references'],'requirements':initial['scene']['completionRequirements'],'partial':fact(partial),'partialGoal':partial['scene']['status'],'full':fact(full),'fullGoal':full['scene']['status'],'fullActionRoll':None,'fullActionProgress':0,'fullActorXp':full['lastResolution']['actorProgression']['xp'],'positionsUnchanged':positions(initial)==positions(full)},'recovery':{'restart':cfg['restarts'],'oldBranch':full['sessionId'],'restoredBranch':restored['sessionId'],'sameFactAndPositions':True,'replay':replay},'regie':{'captures':read('regie-capture-proof.json'),'authority':read('regie-access-proof.json'),'browserObserved':True,'noGenerationOnReads':True},'realProviderCalls':0,'extraUsd':0,'limitations':['Baseline exact second replay is technically unconfirmed; no canonical success claim.','No real supplier emission quality qualification.','Negative elsewhere/unknown presence is native public-handler testing, not a second Docker browser campaign.','Legacy world/rules library components were deterministic, not newly generated.']}
OUT.mkdir(parents=True,exist_ok=True);(OUT/'acceptance.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
selections={'opening-presence-desktop':'browser-launch-after-*.png','clarification-mobile':'browser-reconsider-before.png','concurrent-bob-mobile':'browser-concurrent-bob-*.png','mixed-completion-mobile':'browser-final_scene-bob-390-*.png','known-after-restore-mobile':'browser-known-bob-390-*.png','regie-interpreter':'browser-regie-interpreter.png'}
images=[]
for label,pattern in selections.items():
 source=sorted(ROOT.glob(pattern))[-1];dest=OUT/(label+'.png');shutil.copyfile(source,dest);images.append({'file':dest.name,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
(OUT/'screenshots.json').write_text(json.dumps(images,indent=2)+'\n');print(json.dumps({'written':str(OUT/'acceptance.json'),'screenshots':len(images),'realCalls':0}))
