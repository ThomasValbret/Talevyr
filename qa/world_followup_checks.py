"""Read/replay/authority checks and one later ordinary negotiation admission.
Supplier simulation only. No human roll is triggered by this helper.
"""
import importlib.util,json,hashlib,sqlite3
from pathlib import Path
spec=importlib.util.spec_from_file_location('r',Path(__file__).with_name('world_recipe.py'));r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
OUT=Path(__file__).resolve().parents[1]/'qa/artifacts/vps/world-consequences';before=r.ledger();state=r.native_state();denials=[]
old=r.cfg['commands']['world-grounded-fulfillment-reviewed'];res=r.call('alice',old['path'],'POST',old['body'],status=409,headers={'X-Command-Id':'world-grounded-fulfillment-reviewed','X-Expected-Revision':str(old['revision'])});assert r.ledger()==before;denials.append({'kind':'Old branch command replay after restore','status':409,'effect':'No redirection, no inference'})
a=r.context('alice');b=r.context('bob');path=r.ep('bob')+'/view?actorId='+a['actor'];r.call('bob',path,status=403);denials.append({'kind':'Actor substitution with Bob capability','status':403})
for who in ['alice','bob']:
 for suffix in ['/regie','/regie/export.json','/regie/export.html']:
  r.call(who,r.pb()+suffix,status=403);denials.append({'who':who,'surface':suffix,'status':403})
assert r.ledger()==before and r.native_state()==state
# A normal later action reads the existing relationship implication, not a new
# universal "remembering gives a bonus" rule. Its separate roll remains human.
r.select_response('La discussion reste ouverte. Aster ne prend pas une décision collective à la place des personnages.',kind='simulated_proposal',source='Neutral supplier response; no negotiation success is forced')
result=r.native_action('alice','Je persuade Aster de me laisser vérifier le partage d’eau en rappelant mon aide ponctuelle accomplie.','world-later-negotiation',payload={'targetActorId':'npc_1'})
after=r.snapshot('world-later-negotiation');pending=after['views']['alice']['view'].get('pendingRollRequests',[])
assert pending,'Keep the normal separate human-roll request'
s=r.native_state();request=s['rollArbitration']['pendingRequests'][-1]
# The native request retains its full rule frame. The player projection carries
# its permitted subset; hidden diagnostics are never fetched by the player UI.
frame=request.get('socialResolutionFrame')or request.get('pendingAction',{}).get('socialResolutionFrame')or{}
if not frame:frame=s.get('lastArbitrationDecision',{}).get('socialResolutionFrame')or{}
relationships=[v for v in s['canonicalConsequenceLedger']['records'].values()if v['family']=='relationship'and v['value'].get('lastCommitmentId')=='limited-help']
assert relationships,'Fulfillment must have the existing relationship implication'
proof={'sha':r.SHA,'denials':denials,'denialReadsNoMutationOrInference':True,'laterNegotiation':{'request':{k:request.get(k)for k in ['id','actorId','formula','label','difficulty','stat','skill','status']},'socialResolutionFrame':frame,'canonicalRelationship':[x['value']for x in relationships],'humanRollNotTriggered':True},'realProviderAttempts':0}
(OUT/'followup-authority.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2));print(json.dumps({'denials':len(denials),'negotiationPending':True,'defense':frame.get('defenseProfile'),'realProviderAttempts':0},ensure_ascii=False))
