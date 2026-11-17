"""Two explicitly supplier-simulated causal chains on a copied Lot17 situation.
No new vendor response, real credential, delegation reactivation or G2.
Use after world_stage_setup + world_recipe init/import-fixture.
"""
import importlib.util,json,sys,hashlib,sqlite3
from pathlib import Path
spec=importlib.util.spec_from_file_location('world',Path(__file__).with_name('world_recipe.py'));r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
OUT=Path(__file__).resolve().parents[1]/'qa/artifacts/vps/world-consequences'
CID='divider-repair';PROMISE='limited-help';a=r.context('alice')['actor'];b=r.context('bob')['actor'];state=r.native_state();npc=state['actors']['npcs'][0];location=state['scene']['location'];locid=location
required={'family':'location_state','consequenceId':CID,'field':'condition','equals':'repaired'}
def record(family,cid):return r.native_state()['canonicalConsequenceLedger']['records']['consequence.'+family+'.'+cid]
def supplier(public,row=None):
    value=public+'<gm_ruling>{"mode":"accept","outcome":"final"}</gm_ruling><state_changes>[]</state_changes>'
    if row:value+='<canonical_consequences>'+json.dumps([row],ensure_ascii=False)+'</canonical_consequences>'
    r.select_response(value,kind='simulated_proposal',source='Explicit simulated structured proposal, prose from captured17 when stated; not a new real generation')
def scoped_context(v):
    return {who:{'locations':view.get('view',{}).get('locations'),'known':[{'family':x['family'],'id':x['consequenceId'],'value':x['value']}for x in view.get('view',{}).get('canonicalConsequences',{}).get('records',[])if x['family']in ['commitment','location_state']]}for who,view in v['views'].items()}
def snap(label):
    path=r.ROOT/'captures'/(label+'.json')
    return json.loads(path.read_text()) if path.exists() else r.snapshot(label)
def artifact(name,data):
    (OUT/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2))
if sys.argv[1]=='initial':
    assert not r.cfg.get('causalInitial'),'Keep the first execution; reconcile its explicit command ids, never recreate it'
    if 'world-offer-accepted' not in r.cfg['commands']:r.operator('/canonical-consequences',{'family':'location_state','consequenceId':CID,'actorId':a,'summary':'Situation initiale explicite de la copie : appui instable et joint à reprendre.','data':{'locationId':locid,'label':'Banc de partage','condition':'damaged','accessible':False,'transformations':['Appui instable ; joint à reprendre']}},'world-initial-material')
    start=snap('world-initial');offer='Je peux aider aujourd’hui à remettre l’appui puis le joint en état, sans modifier les marques et sans entretien régulier.'
    public=npc['name']+' accepte cette aide limitée à aujourd’hui, sans modifier les marques et sans entretien régulier.'
    data={'promisorActorId':a,'beneficiaryActorIds':[npc['id']],'text':'Aide ponctuelle au banc de partage','limits':['aujourd’hui','sans entretien régulier'],'conditions':['sans modifier les marques'],'status':'active','acceptedByActorIds':[a,npc['id']],'acceptanceEvidenceByActorId':{a:offer,npc['id']:public},'fulfillmentCondition':required}
    supplier(public,{'family':'commitment','consequenceId':PROMISE,'actorId':a,'evidence':public,'data':data})
    r.native_action('alice',offer,'world-offer-accepted',payload={'expressionClass':'roleplay_utterance','addressedToActorId':npc['id']})
    active=record('commitment',PROMISE);assert active['value']['status']=='active'and active['value']['offerText']==offer
    accepted=snap('world-offer-accepted')
    originals=json.loads((OUT/'diagnosis-before.json').read_text())['results'];partial=next(x for x in originals if x['label']=='appui_partiel');full=next(x for x in originals if x['label']=='joint_annonce_repare')
    row={'family':'location_state','consequenceId':CID,'actorId':a,'evidence':'La pierre cesse de basculer sous la pression de ta main','data':{'locationId':locid,'label':'Banc de partage','condition':'partial_appui_stabilise','transformations':['Appui stabilisé ; joint encore à reprendre']}}
    r.select_response(partial['rawResponse']+'<canonical_consequences>'+json.dumps([row],ensure_ascii=False)+'</canonical_consequences>',kind='simulated_proposal',source='Captured real17 prose '+partial['attemptId']+' PLUS manually authored simulated metadata; historical response is unchanged at source')
    r.native_action('alice','Je reprends par l’appui seulement : avec les outils et les cales fournis, je le remets en place sans toucher aux marques.','world-partial-repair')
    incomplete=snap('world-partial-repair');part=incomplete['canonical']['canonicalConsequenceLedger']['records']['consequence.location_state.'+CID]
    assert part['value']['condition']=='partial_appui_stabilise'and part['value']['accessible']is False
    # A claim of fulfillment from the partial event must not complete the deal.
    claimed=npc['name']+' déclare votre aide accomplie et ne vous demande rien de plus.'
    supplier(claimed,{'family':'commitment','consequenceId':PROMISE,'actorId':a,'evidence':claimed,'data':{'status':'fulfilled','evidenceEventIds':[part['eventId']]}})
    r.native_action('alice','Je souhaite faire constater la fin de mon aide ponctuelle au banc.','world-premature-fulfillment',payload={'expressionClass':'roleplay_utterance'})
    assert record('commitment',PROMISE)['value']['status']=='active'
    premature=snap('world-premature-fulfillment')
    public_response=full['rawResponse'];from branch_demo.state_changes import split_changes
    from branch_demo.narrative_adjudication import split_gm_ruling
    prose,_=split_changes(public_response);prose,_=split_gm_ruling(prose)
    evidence=prose.split('.')[0]+'.'
    row={'family':'location_state','consequenceId':CID,'actorId':a,'evidence':evidence,'data':{'locationId':locid,'label':'Banc de partage','condition':'repaired','accessible':True,'transformations':['Appui stabilisé ; joint repris ; fonction rétablie']}}
    r.select_response(public_response+'<canonical_consequences>'+json.dumps([row],ensure_ascii=False)+'</canonical_consequences>',kind='simulated_proposal',source='Captured real17 prose '+full['attemptId']+' PLUS manually authored simulated metadata; not a real new response')
    r.native_action('alice','Je reprends maintenant le joint avec le mortier fourni, en préservant les marques et le tracé.','world-complete-repair')
    repaired=record('location_state',CID);assert repaired['value']['condition']=='repaired'and repaired['value']['accessible']is True
    completed=snap('world-complete-repair')
    public=npc['name']+' constate que votre aide ponctuelle au banc est accomplie. Aucun entretien régulier ne vous est attribué.'
    supplier(public,{'family':'commitment','consequenceId':PROMISE,'actorId':a,'evidence':public,'data':{'status':'fulfilled','evidenceEventIds':[repaired['eventId']]}})
    r.native_action('alice','Je demande à nouveau de constater la fin de mon aide ponctuelle au banc remis en état, sans entretien régulier.','world-grounded-fulfillment-reviewed',payload={'expressionClass':'roleplay_utterance'})
    fulfilled=record('commitment',PROMISE);assert fulfilled['value']['status']=='fulfilled';assert fulfilled['value']['limits']==data['limits']and fulfilled['value']['offerText']==offer
    final=snap('world-grounded-fulfillment-reviewed');before_replay=r.ledger();r.native_action('alice','Je demande à nouveau de constater la fin de mon aide ponctuelle au banc remis en état, sans entretien régulier.','world-grounded-fulfillment-reviewed',payload={'expressionClass':'roleplay_utterance'});assert r.ledger()==before_replay;assert record('commitment',PROMISE)==fulfilled
    r.cfg['causalInitial']={'offer':offer,'npc':npc['id'],'materialEvent':repaired['eventId'],'commitmentEvent':fulfilled['eventId'],'native':r.cfg['alice']['native']};r.persist()
    saved=r.save('world-effects-save');artifact('causal-initial',{'sha':r.SHA,'kind':'Captured17 prose + explicit supplier-only simulated metadata','party':r.cfg['party'],'sourceImport':r.cfg['fixtureImport'],'initial':scoped_context(start),'accepted':scoped_context(accepted),'partial':scoped_context(incomplete),'prematureRejected':scoped_context(premature),'repaired':scoped_context(completed),'fulfilled':scoped_context(final),'unchangedReplay':True,'materialEvent':repaired['eventId'],'commitmentEvent':fulfilled['eventId'],'save':saved,'realProviderAttempts':0})
    print(json.dumps({'phase':'initial','repair':repaired['value']['condition'],'commitment':fulfilled['value']['status'],'save':saved,'replayNoSecondAttempt':True,'realProviderAttempts':0}))
elif sys.argv[1]=='resume':
    assert r.cfg.get('causalInitial') and not r.cfg.get('causalResume')
    before=r.snapshot('world-before-restart');costs=r.ledger();r.restart();restored=r.restore('world-effects-save','world-effects-restore');after=r.snapshot('world-after-normal-restore')
    for key in ['canonicalConsequenceLedger','actorBeliefRuntime']:
        assert after['canonical'][key]==before['canonical'][key],key
    assert after['views']['alice']['view']['locations']==before['views']['alice']['view']['locations']
    assert [(x['id'],x.get('biography'))for x in after['canonical']['actors']['humans']]==[(x['id'],x.get('biography'))for x in before['canonical']['actors']['humans']]
    assert r.ledger()==costs
    response='L’aide ponctuelle accomplie ne vous impose pas d’entretien régulier. La discussion reste ouverte sur la vérification du prochain tour d’eau ; personne ne décide pour vos compagnons.'
    supplier(response)
    # A later normal exchange after a real process loss, not just a regie read.
    r.native_action('alice','Je souhaite relire notre accord d’aide ponctuelle au banc avant de décider de la suite.','world-later-agreement-read',payload={'expressionClass':'roleplay_utterance'})
    assert record('commitment',PROMISE)['value']['status']=='fulfilled'
    # Deliberate synthetic context pressure, not twelve further played scenes.
    for i in range(12):
        r.operator('/canonical-consequences',{'family':'clue','consequenceId':'pressure-'+str(i),'actorId':a,'summary':'Note neutre de pression synthétique '+str(i),'data':{'label':'Note neutre '+str(i),'text':'Événement sans lien avec le banc ni son entretien.','informationKind':'observation'}},'world-pressure-'+str(i))
    # First pressure attempt: canonical notes may not displace the table log.
    # Preserve the measured result below; the separate pressure phase uses table_talk.
    r.native_action('alice','Que reste-t-il de mon aide ponctuelle au banc et de son état matériel ?','world-distant-recall',payload={'expressionClass':'roleplay_utterance'})
    requests=[json.loads(line)for line in(r.ROOT/'supplier-simulation.jsonl').read_text().splitlines()]
    last=requests[-1];prompt='\n'.join(str(m.get('content')or'')for m in last['request']['messages']if m.get('role')=='user')
    assert 'Known durable world/commitment consequences' in prompt and 'divider-repair'in prompt and 'limited-help'in prompt
    recent=prompt.split('Recent table log:\n',1)[-1].split('Return a short public GM reaction',1)[0]
    absent=not('appui' in recent.lower()or'remis en état'in recent.lower()or'aide ponctuelle accomplie'in recent.lower())
    after_recall=r.snapshot('world-after-distant-recall')
    assert record('location_state',CID)['value']['condition']=='repaired'
    assert record('commitment',PROMISE)['value']['status']=='fulfilled'
    r.cfg['causalResume']={'restored':restored,'oldNative':before['canonical']['sessionId'],'newNative':after['canonical']['sessionId'],'ledgerUnchangedByRestore':True,'historyPressure':'12 explicitly synthetic canonical notes','factsNotInRecentWindow':absent};r.persist()
    artifact('causal-resume',{'sha':r.SHA,'kind':'Actual Docker and service restart, normal restored branch; supplier simulated','restart':r.cfg['restarts'][-1],'restore':r.cfg['causalResume'],'before':scoped_context(before),'after':scoped_context(after),'afterRecall':scoped_context(after_recall),'actualRequestSha256':hashlib.sha256(json.dumps(last['request'],sort_keys=True).encode()).hexdigest(),'durableFactsSelected':True,'notModelReasoningQualification':True,'realProviderAttempts':0})
    print(json.dumps({'phase':'resume','native':r.cfg['alice']['native'],'ledgerPreserved':True,'durablePromptSelected':True,'oldFactsAbsentRecent':absent,'realProviderAttempts':0}))
elif sys.argv[1]=='pressure':
    assert r.cfg.get('causalResume') and not r.cfg.get('causalPressure')
    before=r.ledger()
    for i in range(12):
        r.native_action('alice',f'Note de pression synthétique {i} : ceci éprouve seulement l’historique technique, rien ne change dans la fiction.','world-table-context-'+str(i),payload={'expressionClass':'table_talk'})
    assert r.ledger()==before,'Synthetic table talk must not infer'
    supplier('Vous pouvez discuter de la suite dans les limites de l’aide déjà donnée. Aucun nouvel engagement n’est pris à votre place et le groupe reste libre de ses décisions.')
    r.native_action('alice','Je consulte l’état du banc et les engagements que je connais avant de décider de la suite.','world-pressure-native-recall',payload={'expressionClass':'roleplay_utterance'})
    req=json.loads((r.ROOT/'supplier-simulation.jsonl').read_text().splitlines()[-1]);prompt='\n'.join(str(m.get('content')or'')for m in req['request']['messages']if m.get('role')=='user')
    recent=prompt.split('Recent table log:\n',1)[-1].split('Return a short public GM reaction',1)[0]
    assert 'pression synthétique'in recent
    assert '"condition": "repaired"'not in recent and 'aide ponctuelle au banc est accomplie'not in recent
    assert 'Known durable world/commitment consequences'in prompt and 'divider-repair'in prompt and 'limited-help'in prompt
    r.cfg['causalPressure']={'oldFactAbsentRecent':True,'history':'12 explicitly synthetic table_talk contributions through normal handlers, no inferrence','nativeContextContainsKnownMaterialAndCommitment':True,'extraVendorCalls':0};r.persist()
    artifact('causal-pressure',{'sha':r.SHA,'probe':r.cfg['causalPressure'],'sourceRequestHash':hashlib.sha256(json.dumps(req['request'],sort_keys=True).encode()).hexdigest(),'recentLog':recent,'knownFrame':prompt.split('Known durable world/commitment consequences',1)[1].split('Optional ≤',1)[0],'claim':'Native context recovery only. The supplier is simulated, no real interpretation qualification.'})
    print(json.dumps(r.cfg['causalPressure']))
else:raise ValueError('Unknown phase')
