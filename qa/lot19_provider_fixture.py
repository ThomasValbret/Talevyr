"""Supplier simulation for the isolated lot19 qualification stage only.
No real key or external network. Finance, authority and engine remain real.
"""
import hashlib,json,os,uuid
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(os.environ.get('TALEVYR_BETA_ROOT','')).resolve()
assert ROOT==Path('/var/lib/talevyr-lot19/stage/control')
assert os.environ.get('TALEVYR_LOT19_SIMULATION')=='1'
assert not os.environ.get('OPENAI_API_KEY') and not os.environ.get('ANTHROPIC_API_KEY')
from beta import provider_transport
from branch_demo.regie import clean

def _answer(payload):
    messages=payload.get('messages') or []
    user='\n'.join(str(m.get('content') or '') for m in messages if m.get('role')=='user')
    if user.startswith('Provider validation probe.'):
        return 'Probe simulé lot19 : authentification et rôle MJ acceptés sans transport réel.'
    try:request=json.loads(user)
    except (ValueError,TypeError):request={}
    task=str(request.get('task') or '')
    frame=(request.get('campaignFrame') or {}).get('accepted') or {}
    place=((frame.get('locations') or [{'name':'La place','id':'place'}])[0])
    if 'scenario_plan' in task:
        place_name=place.get('name','La place')
        return json.dumps({
            'title':'Deux compagnons, une table','summary':'À '+place_name+', deux compagnons IA ont des priorités distinctes. Les humains décident.',
            'publicWorldBrief':'Cadre jouable sans décider à la place des humains.','tone':'Coopération ouverte',
            'openingPressure':'Une situation à traiter sans confiscation des choix.','fronts':[{'name':'La table','pressure':'Les PJ IA proposent, les humains tranchent'}],
            'beats':[{'label':'Présentation','purpose':'Établir des identités distinctes'},{'label':'Décision','purpose':'Laisser l’humain décider'}],
            'npcHooks':['Un témoin discret'],'memorySeeds':['Les compagnons n’agissent pas sans délégation.'],
            'hiddenTruth':'Le grippage du signal est mécanique; aucune issue n’est imposée aux humains.',
            'objective':'Comprendre la clinique et décider ensemble sans usurper l’agency humaine.',
            'openingLocation':place_name,
            'leadWeb':[
                {'id':'clinique_registre','playerView':'Le registre de la clinique est consultable depuis l’accueil.','hiddenMeaning':'Les identités factices y apparaissent en clair.','front':'La table'},
                {'id':'temoin_discret','playerView':'Un témoin discret a vu qui a déposé les dossiers.','hiddenMeaning':'Il peut orienter sans décider à votre place.','front':'La table'},
            ],
        },ensure_ascii=False)
    if 'npc_and_cast' in task:
        rows=request.get('currentNpcs') or []
        return json.dumps({'npcUpdates':[{'id':row.get('id'),'name':('Mira' if i==0 else 'Soren'),'role':row.get('role','Habitant'),'voice':'Distincte','hook':'Priorité propre','agenda':'Objectif distinct','secret':''} for i,row in enumerate(rows[:2])],'castNotes':['Identités distinctes'],'memorySeeds':[]},ensure_ascii=False)
    if 'opening_frame' in task:
        ref=(request.get('locationContract') or {}).get('locationRef') or {'id':place.get('id'),'label':place.get('name','La place')}
        if not ref.get('id'):
            locs=((request.get('campaignFrame') or {}).get('accepted') or {}).get('locations') or []
            if locs:ref={'id':locs[0].get('id'),'label':locs[0].get('name') or locs[0].get('label') or 'La place'}
        label=ref.get('label') or place.get('name','La place')
        presence=request.get('presenceContract') or {}
        actors=presence.get('actors') or []
        positions=[]
        for row in actors:
            if not isinstance(row,dict):continue
            aid=row.get('id') or ''
            if not str(aid).startswith(('player_human','ai_')):continue
            established=row.get('currentLocation')
            if isinstance(established,str) and established.strip():
                positions.append({'actorId':aid,'locationRef':{'id':ref.get('id'),'label':label} if established in {ref.get('id'),label} else {'id':ref.get('id'),'label':label}})
            else:
                positions.append({'actorId':aid,'locationRef':{'id':ref.get('id'),'label':label}})
        # Deduplicate while preserving order.
        seen=set();positions=[p for p in positions if p['actorId'] not in seen and not seen.add(p['actorId'])]
        return json.dumps({
            'locationRef':ref,
            'title':'Ouverture à '+label,
            'text':'À '+label+', la table s’ouvre sans décider à votre place. Deux compagnons distincts attendent vos consignes concrètes. Observez, parlez ou proposez une action : aucun choix humain n’est confisqué.',
            'openingPressure':'Décidez librement avant que la clinique referme ses dossiers.',
            'firstChoices':['Parler au témoin','Observer le registre','Proposer une action concertée'],
            'memorySeeds':['Les compagnons IA ont des priorités distinctes et n’agissent pas sans délégation.'],
            'initialPositions':positions,
        },ensure_ascii=False)
    if 'gm_presenter' in task or 'companion' in task or 'npc_director' in task:
        return 'Réponse simulée lot19 : le personnage agit selon son identité, sans remplacer un choix humain non délégué.'
    return 'Réponse simulée lot19.'

def send_once(payload,secret,timeout):
    assert secret.startswith('SYNTHETIC-LOT19-'),'Real credentials are forbidden in this recipe'
    answer=_answer(payload)
    inp=max(1,len(json.dumps(payload,ensure_ascii=False).encode())//4);out=max(1,len(answer.encode())//4)
    response={'id':'SIMULATED-LOT19-'+uuid.uuid4().hex,'object':'chat.completion','model':payload['model'],'service_tier':payload.get('service_tier','default'),'choices':[{'index':0,'message':{'role':'assistant','content':answer},'finish_reason':'stop'}],'usage':{'prompt_tokens':inp,'completion_tokens':out,'total_tokens':inp+out,'prompt_tokens_details':{'cached_tokens':0}},'_talevyr_simulation':True}
    with (ROOT/'supplier-simulation.jsonl').open('a') as f:
        f.write(json.dumps(clean({'utc':datetime.now(timezone.utc).isoformat(),'simulation':True,'realProviderAttempts':0,'request':payload,'response':response}),ensure_ascii=False)+'\n')
    return response

provider_transport.send_once=send_once
app=provider_transport.app
@app.on_event('startup')
def fixture_identity():
    source=Path(__file__).resolve()
    (ROOT/'transport/simulation-identity.json').write_text(json.dumps({'pid':os.getpid(),'source':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'simulation':'supplier send_once only','realProviderAttempts':0}))
