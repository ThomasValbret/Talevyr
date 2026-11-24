"""Expurgated read-only acceptance proof from the already played isolated recipe.
No application import, generation, secret export, business mutation or rerun.
Execute: python qa/ordinary_acceptance_proof.py
Private case/capture paths are fixed and must never point to the live beta.
"""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path('/var/lib/talevyr-ordinary-preparation/stage/control')
assert ROOT.resolve()==ROOT and not ROOT.is_symlink() and ROOT.is_dir()
OUT=Path(__file__).resolve().parents[1]/'qa/artifacts/vps/ordinary-preparation'
OUT.mkdir(parents=True,exist_ok=True)
def load(relative):
 p=ROOT/relative;assert p.resolve().is_relative_to(ROOT)and not p.is_symlink();return json.loads(p.read_text())
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def state(label):return load('captures/'+label+'.json')['canonical']
def known(snapshot,cid):
 rows={}
 for who,v in snapshot.get('views',{}).items():
  values=v.get('view',{}).get('canonicalConsequences',{}).get('records',[])
  match=next((x for x in values if x.get('family')=='location_state'and x.get('consequenceId')==cid),None)
  rows[who]=None if match is None else {'condition':match.get('value',{}).get('condition'),'accessible':match.get('value',{}).get('accessible'),'eventId':match.get('eventId'),'knowledgeStatus':match.get('knowledgeStatus')}
 return rows
def material(label,cid):
 snap=load('captures/'+label+'.json');s=snap['canonical'];record=s.get('canonicalConsequenceLedger',{}).get('records',{}).get('consequence.location_state.'+cid)
 return {'capture':label,'sha':snap['sha'],'utc':snap['utc'],'sceneStatus':s['scene']['status'],'progress':s['scene']['progress'],'objective':s['scene']['objective'],'contractSha256':digest(s['scene'].get('preparedObjective')),'requirementsSha256':digest(s['scene'].get('completionRequirements')),'fact':None if not record else {'id':record['consequenceId'],'eventId':record['eventId'],'eventSeq':record['eventSeq'],'visibility':record['visibility'],'locationId':record['value']['locationId'],'label':record['value']['label'],'condition':record['value']['condition'],'accessible':record['value'].get('accessible')},'actorKnownVersions':known(snap,cid),'xp':[a.get('progression',{}).get('xp')for a in s['actors']['humans']]}
probe=load('cases/first-probe-harness-failure/outcome.json')
legacy=load('cases/ordinary-clock-before-correction/outcome.json')
primary=load('cases/ordinary-canonical-completion/outcome.json')
witness=load('witness-outcome.json')
opening=material('corrected-opening','sluice-latch');partial=material('corrected-partial','sluice-latch');complete=material('corrected-complete-settled','sluice-latch');restored=material('corrected-after-normal-restore','sluice-latch')
assert opening['fact']is None and partial['fact']['condition']=='partially_repaired'and partial['sceneStatus']=='active'
assert complete['fact']['condition']=='repaired'and complete['sceneStatus']=='resolved'and complete['progress']==0
assert complete['fact']==restored['fact']and complete['xp']==restored['xp']==[2,2]
assert len({x['contractSha256']for x in [opening,partial,complete,restored]})==1
assert len({x['requirementsSha256']for x in [opening,partial,complete,restored]})==1
invalid=state('invalid-preparation-actual');accepted=state('preparation-accepted')
assert not invalid['scene'].get('completionRequirements')and not invalid['scene'].get('preparedObjective')
assert all(invalid['preparationArtifacts']['tasks'][k]==accepted['preparationArtifacts']['tasks'][k]for k in ['world_context','rules_context'])
wo=material('witness-opening','hoist-brake');wr=material('witness-after-normal-restore','hoist-brake')
assert wo['fact']is None and wr['fact']['condition']=='repaired'and wr['sceneStatus']=='resolved'and wr['xp']==[2,2]
assert wo['contractSha256']==wr['contractSha256']and wo['requirementsSha256']==wr['requirementsSha256']
assert complete['fact']['locationId']!=wr['fact']['locationId']and complete['fact']['id']!=wr['fact']['id']
# Whitelist browser metadata: neither storageState nor the raw body/result/state
# is exported. Receipts contain synthetic ids; texts are retained in private traces.
browser=[]
for file in sorted(ROOT.glob('browser-*.json')):
 if 'session' in file.name:continue
 data=json.loads(file.read_text());events=[]
 for row in data.get('rows',[]):
  action=row.get('action','')
  if action.startswith('actual browser') or action.startswith('explicit pilot'):
   result=row.get('result')or{};receipt=row.get('receipt')or{}
   events.append({'who':row.get('who'),'action':action,'status':row.get('status'),'id':receipt.get('id')or result.get('id'),'native':receipt.get('native')or result.get('native'),'actorId':receipt.get('actorId'),'text':receipt.get('text')if action=='actual browser contribution'else None,'command':row.get('command'),'expressionClass':row.get('expressionClass')})
 if events:browser.append({'file':file.name,'utc':data.get('utc'),'inputWidth':data.get('inputWidth'),'contextParty':data.get('party'),'events':events,'jsErrors':data.get('errors',[])})
assert any(x['inputWidth']==390 and any(e['action']=='actual browser creation'for e in x['events'])for x in browser)
assert all(not x['jsErrors']for x in browser)
proof={'base':'445596e1f4b8f2f60188aa1f8b259a68488679e3','finalQualifiedApplication':'f37706289a72e84f16e1ce20448d49dc63f8e239','kind':'Application contract qualification using explicitly simulated supplier bytes, never real narrative quality','realProviderCalls':0,'additionalRealUsd':'0','firstProbeHarnessFailure':{'party':probe['party'],'status':probe['status'],'grantRevoked':probe['grantRevoked'],'attempts':probe['attempts'],'result':'No scenario plan was sent. The fixture lacked the normal accounted server validation probe. Unknown simulated reservation retained; no blind retry.'},'invalidPreparation':{'party':legacy['party'],'reason':invalid['asyncPreparation']['tasks']['scenario_plan']['failureReason'],'sceneUntouchedBeforeAccept':True,'worldAndRulesCheckpointsExactlyReused':True,'refusedProposalOrigin':'New synthetic preparation with deliberately unaccepted location reference; not a historical captured proposal'},'legacyClockQualityFailure':{'party':legacy['party'],'sha':'871450efb5eb60b7dbc7c89cbb9741c2649c3550','nativeRawDice':legacy['nativeRawRolls'],'progress':legacy['progress'],'status':legacy['status'],'result':legacy['qualityFault'],'restartAndRestorePreserved':True,'noFillerRollsAdded':True},'primary':{'party':primary['party'],'sourceApplication':primary['sourceApplication'],'modeDefinedBeforePlay':state('corrected-opening')['scene']['preparedObjective']['completionMode'],'initial':opening,'partial':partial,'complete':complete,'afterRestore':restored,'conditionAndProvenanceExactAcrossAllSteps':True,'causalActionsRawDice':[],'initializationRolls':'Native bootstrap initiative draws are not part of these causal action resolutions and were never overridden','resolution':'Native direct freeform resolution with explicit accepted GM ruling; no roll required, no bonus or progress manufactured','commands':primary['commands'],'replay':primary['replay'],'restart':load('cases/ordinary-canonical-completion/recipe.json')['restarts'][-1],'grantRevoked':True},'distinctWitness':{'party':witness['party'],'sourceApplication':witness['sha'],'genreChosenThroughBrowser':'science_fiction','initial':wo,'afterNormalRestore':wr,'summaryXp':witness['summaryXp'],'replay':witness['replay'],'restart':witness['restart'],'grantRevoked':True,'actualMobileCreationActionSaveAndRestore':True},'preparationProvenance':{'worldAndRules':'Deterministic compatible library foundations chosen by normal genre/default path; never represented as newly generated provider output','scenarioPlan':'New explicit synthetic supplier plan for each case, references copied from actual accepted frame','npcDistribution':'New explicit synthetic supplier response, stable actor ids from actual request','opening':'New explicit synthetic supplier response, exact accepted locationRef from actual request','historicalPlanOrCastCopied':False,'fixtureMutationBoundary':'provider_transport.send_once only; actual parser, authorization, validation, persistence, rules and projections remain in force','operatorSceneReframeCalls':0,'businessSqlWritesByRecipe':0},'browserEvents':browser,'browserLimits':['Codex-operated Chromium on VPS loopback; not two independent human players or authenticated exterior observation.','Account invitation, seat biography/ready and explicit synthetic financing configuration were exercised by legitimate APIs; creation/preparation/launch/causal text and manual roll/yield gestures were real browser controls.','Earlier browser final metadata omitted party; association uses durable contribution/native ids, visible unique party labels and timestamps. Later artifacts include explicit context.','Two earlier save network-body observers stalled after server completion; same command receipts recovered through normal API without second save. The witness save was fully observed through normal portal UI.','Capture named corrected-after-restore predates successful restore because a save receipt was unavailable in the harness; corrected-after-normal-restore is the actual restored branch.'],'providerLimits':['No real provider inference; no claim that a model will emit the schema or provide adequate narrative quality.','G2 not retried; historical unknown reservations are not released or replaced.']}
screenshots={
 'creation-desktop.png':'browser-creation-before-1794935813020.png',
 'partial-mobile.png':'browser-known-alice-390-1794935879010.png',
 'complete-mobile.png':'browser-known-bob-390-1794935929859.png',
 'restored-mobile.png':'browser-known-alice-390-1794936148282.png',
 'witness-creation-mobile.png':'browser-creation-before-1794936299647.png',
 'witness-restored-mobile.png':'browser-known-alice-390-1794936715543.png',
}
proof['uniqueBrowserContributionIds']=sorted({e['id']for b in browser for e in b['events']if e['action']=='actual browser contribution'and e.get('id')})
proof['screenshots']=[]
for target,source in screenshots.items():
 src=ROOT/source;assert src.is_file() and not src.is_symlink()
 dst=OUT/target;shutil.copy2(src,dst)
 proof['screenshots'].append({'file':target,'sourcePrivateFile':source,'sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'reviewed':'Visible synthetic player/organizer UI only; no login field, private code or token displayed'})
(OUT/'acceptance.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2))
print(json.dumps({'proof':str(OUT/'acceptance.json'),'primaryComplete':True,'witnessComplete':True,'noGenerationOrMutation':True}))
