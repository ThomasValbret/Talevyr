"""Supplier-only replay for the isolated faithful-intentions recipe.
No real key, model transport or external network is used. Normal finance, engine,
authority, validation and persistence remain in place. A root-owned fixture text
is selected explicitly between requests, never from player-controlled paths.
"""
import json,os,uuid,hashlib,time,re
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(os.environ.get('TALEVYR_BETA_ROOT','')).resolve()
assert ROOT==Path('/var/lib/talevyr-faithful-intentions/stage/control')
assert os.environ.get('TALEVYR_FAITHFUL_SIMULATION')=='1'
assert not os.environ.get('OPENAI_API_KEY') and not os.environ.get('ANTHROPIC_API_KEY')
from beta import provider_transport
from branch_demo.regie import clean

def preparation_response(payload,selected):
    """Explicit synthetic scenario, references copied from actual request only.
    This supplies provider bytes, never calls engine/validator/persistence.
    The task is a server-generated preparation function, not player text routing.
    """
    request=None
    for message in payload.get('messages',[]):
        if message.get('role')!='user':continue
        try: candidate=json.loads(str(message.get('content')or''))
        except (ValueError,TypeError):continue
        if isinstance(candidate,dict) and candidate.get('task'):request=candidate
    if request is None:
        # The existing normal finance setup performs an accounted server probe
        # before preparation. This is a separate explicitly simulated function.
        probe=any(m.get('role')=='user' and str(m.get('content')or'').startswith('Provider validation probe.')for m in payload.get('messages',[]))
        assert probe,'Select an explicit game-action fixture; this preparation fixture serves only known tasks and the normal launch probe'
        return 'Une communauté vous accueille autour d’un travail ordinaire à reprendre, sans décider à votre place.'
    assert request is not None,'Preparation fixture cannot serve a game action'
    variant=selected.get('variant','sluice')
    assert variant in ['sluice','hoist']
    cid,label,detail=('sluice-latch','Vanne de répartition','une vanne dont la tringlerie est désalignée') if variant=='sluice' else ('hoist-brake','Frein du treuil','un treuil dont le frein ne tient plus la charge')
    frame=(request.get('campaignFrame')or{}).get('accepted')or{}
    place=next(p for p in frame['locations']if p['id']==frame['sceneLocationId'])
    objective='Rendre '+label.lower()+' utilisable pour reprendre le travail, par une méthode librement choisie.'
    task=request['task']
    if task=='enrich_or_replace_scenario_plan_for_launch_preparation':
        data={'title':'Le travail en suspens','summary':'À '+place['name']+', les habitants vous montrent '+detail+'. Le travail commun attend une intervention prudente; chacun peut proposer sa méthode ou refuser.',
            'publicWorldBrief':'Les lieux vivent de travaux ordinaires et de négociations. Personne ne parle à la place des personnages.',
            'tone':'Proximité et entraide sans obligation collective','openingPressure':'Une intervention prudente peut rétablir le mécanisme; une stabilisation partielle laisse encore une restriction.',
            'fronts':[{'name':'Le chantier','pressure':'Les travailleurs cherchent une solution utilisable'},{'name':'Les convoyeurs','pressure':'Ils peuvent attendre ou réorganiser leur travail'}],
            'beats':[{'label':'Observer le dispositif','purpose':'Déterminer ce qui reste possible sans promettre la réussite'},{'label':'Essayer et vérifier','purpose':'Distinguer une aide partielle du fonctionnement rétabli'}],
            'npcHooks':['Une personne connaît la procédure habituelle','Une autre souhaite négocier la reprise du travail'],
            'memorySeeds':['Le mécanisme n’est pas encore établi comme fonctionnel.'],
            'hiddenTruth':'Le problème est matériel et ordinaire; aucune conspiration ne dicte les choix des personnages.',
            'objective':objective,'openingLocation':place['name'],
            'leadWeb':[{'id':'observe-work','playerView':'Le mécanisme est à portée d’observation.','hiddenMeaning':'On peut distinguer le réglage et la vérification.','front':'Le chantier'}, {'id':'ask-workers','playerView':'Les travailleurs peuvent décrire les précautions ordinaires.','hiddenMeaning':'La coopération peut éviter une méthode dangereuse.','front':'Les convoyeurs'}],
            'completionMode':'canonical_requirements',
            'completionRequirements':[{'family':'location_state','consequenceId':cid,'field':'condition','equals':'repaired'}],
            'consequenceReferences':[{'family':'location_state','consequenceId':cid,'locationId':place['id'],'label':label}]}
        if selected.get('invalidReference'):data['consequenceReferences'][0]['locationId']='unaccepted-private-place'
    elif task=='refine_npc_and_cast_for_launch_preparation':
        data={'npcUpdates':[{'id':row['id'],'name':('Lise Morel'if i==0 else 'Aubin Vernet'),'role':row.get('role','Habitant'),'voice':'Directe et concrète'if i==0 else'Calme et pratique','hook':'Expliquer les précautions'if i==0 else'Discuter la reprise du travail','agenda':'Un ouvrage sûr'if i==0 else'Une organisation librement acceptée','secret':''}for i,row in enumerate(request.get('currentNpcs',[])[:2])], 'castNotes':['Intérêts distincts sans engagement imposé aux PJ.'],'memorySeeds':[]}
    elif task=='write_opening_frame_for_launch_preparation':
        ref=request['locationContract']['locationRef'];names=request.get('npcNames')or['Une travailleuse','Un convoyeur']
        data={'locationRef':ref,'title':'Un travail à reprendre','text':'À '+ref['label']+', '+names[0]+' vous montre '+detail+'. Un appui provisoire peut stabiliser l’ensemble, mais ne suffira pas à rétablir sa fonction. Les outils ordinaires et les précautions sont expliqués sur place.\n\nVous pouvez observer, demander une aide, essayer une intervention ou décliner. Après une réparation, il faudra vérifier que le mécanisme remplit sa fonction avant de reprendre le travail. Personne ne décide à votre place.', 'openingPressure':'Le travail attend une solution utilisable, sans échéance artificielle.','firstChoices':['Observer le mécanisme','Demander les précautions','Proposer un réglage, une pièce de remplacement ou une autre intervention prudente','Décliner cette aide sans être engagé à la place du personnage'], 'memorySeeds':['La stabilisation provisoire n’est pas une réparation complète.']}
        # Structured positions are explicit provider proposals. The server must
        # validate and commit them; this fixture never writes an actor position.
        roster=(request.get('presenceContract')or{}).get('actors')
        if not isinstance(roster,list):
            roster=[{'id':r['id'],'name':r.get('id'),'currentLocation':None}for r in (request.get('campaignFrame')or{}).get('characters',[])]
        humans=(request.get('campaignFrame')or{}).get('characters',[])
        separated=humans[1]['id']if selected.get('separateSecondPlayer')and len(humans)>1 else None
        other=next((p for p in frame['locations']if p['id']!=place['id']),None)
        assert not separated or other,'Separated fixture requires another accepted place; do not invent one'
        initial=[]
        for actor in roster:
            current=actor.get('currentLocation');chosen=None
            if current:
                chosen=next((p for p in frame['locations']if current in [p['id'],p['name'],*p.get('aliases',[])]),None)
                assert chosen,'An existing position must not be silently replaced'
            if chosen is None:chosen=other if actor['id']==separated else place
            initial.append({'actorId':actor['id'],'locationRef':{'id':chosen['id'],'label':chosen['name']}})
        data['initialPositions']=initial
        if separated:
            data['text']='À '+ref['label']+', '+names[0]+' présente '+detail+'. Les personnes présentes peuvent observer le montage et proposer une intervention. Chacun garde la position de son propre point de vue ; une personne éloignée ne manipule pas ce mécanisme à distance.\n\nLes outils ordinaires et les précautions sont expliqués sur place. Une stabilisation partielle ne rétablit pas la fonction complète. Les personnages gardent leur choix de méthode et peuvent décliner.'
    else:raise AssertionError('Unsupported provider task; select an explicit new fixture')
    return json.dumps(data,ensure_ascii=False)

def send_once(payload,secret,timeout):
    assert secret.startswith('SYNTHETIC-FAITHFUL-'),'Real credentials are forbidden in this recipe'
    fixture=ROOT/'supplier-response.json'
    assert fixture.is_file() and not fixture.is_symlink(),'Select an explicit captured or simulated response before dispatch'
    selected=json.loads(fixture.read_text())
    assert selected.get('kind') in {'captured_replay','simulated_proposal','synthetic_probe'}
    assert isinstance(selected.get('text'),str) and selected['text'].strip()
    barrier=selected.get('barrier')
    if barrier:
        assert isinstance(barrier,str)and re.fullmatch('[a-zA-Z0-9_-]{1,60}',barrier)
        gate=ROOT/'supplier-barriers'/barrier
        assert gate.is_dir()and not gate.is_symlink()
        entered={'utc':datetime.now(timezone.utc).isoformat(),'pid':os.getpid(),'supplierBoundaryOnly':True,'timeoutSeconds':timeout}
        (gate/'entered.json').write_text(json.dumps(entered))
        deadline=time.monotonic()+min(45,max(1,float(timeout)))
        while not(gate/'release').is_file():
            assert time.monotonic()<deadline,'Controlled simulated provider barrier timed out; preserve uncertain reservation honestly'
            time.sleep(.01)
    # No import or invocation of the real transport, SDK, fallback or preparation
    # generator. The systemd fixture unit independently forbids INET sockets.
    answer=preparation_response(payload,selected)if selected.get('mode')=='preparation'else selected['text'];inp=max(1,len(json.dumps(payload,ensure_ascii=False).encode())//4);out=max(1,len(answer.encode())//4)
    if selected.get('nextText'):
        assert isinstance(selected['nextText'],str)and selected['nextText'].strip()
        following={k:v for k,v in selected.items()if k not in {'barrier','nextText','mode'}}
        following.update(text=selected['nextText'],source=str(selected.get('source',''))+'; predetermined subsequent provider reply')
        temp=fixture.with_name('supplier-response.next-'+uuid.uuid4().hex+'.json')
        temp.write_text(json.dumps(following,ensure_ascii=False));os.chmod(temp,0o600);os.replace(temp,fixture)
    response={'id':'SIMULATED-FAITHFUL-'+uuid.uuid4().hex,'object':'chat.completion','model':payload['model'],'service_tier':payload.get('service_tier','default'),'choices':[{'index':0,'message':{'role':'assistant','content':answer},'finish_reason':'stop'}],'usage':{'prompt_tokens':inp,'completion_tokens':out,'total_tokens':inp+out,'prompt_tokens_details':{'cached_tokens':0}},'_talevyr_simulation':True}
    with (ROOT/'supplier-simulation.jsonl').open('a')as f:
        f.write(json.dumps(clean({'utc':datetime.now(timezone.utc).isoformat(),'simulation':True,'realProviderAttempts':0,'fixtureKind':selected['kind'],'fixtureSource':selected.get('source','explicit protected fixture'),'request':payload,'response':response}),ensure_ascii=False)+'\n')
    return response

provider_transport.send_once=send_once
app=provider_transport.app
@app.on_event('startup')
def fixture_identity():
    source=Path(__file__).resolve()
    (ROOT/'transport/simulation-identity.json').write_text(json.dumps({'pid':os.getpid(),'source':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'simulation':'supplier send_once only; no real network transport','realProviderAttempts':0}))
