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
        return json.dumps({
            'title':'Deux compagnons, une table','summary':'À '+place.get('name','La place')+', deux compagnons IA ont des priorités distinctes. Les humains décident.',
            'publicWorldBrief':'Cadre jouable sans décider à la place des humains.','tone':'Coopération ouverte',
            'openingPressure':'Une situation à traiter sans confiscation des choix.','fronts':[{'name':'La table','pressure':'Les PJ IA proposent, les humains tranchent'}],
            'beats':[{'label':'Présentation','purpose':'Établir des identités distinctes'},{'label':'Décision','purpose':'Laisser l’humain décider'}],
            'npcHooks':['Un témoin discret'],'memorySeeds':['Les compagnons n’agissent pas sans délégation.'],
            'hiddenTruth':'Aucune issue n’est imposée.','objective':'Traiter la situation sans usurper l’agency humaine.',
            'openingLocation':place.get('name','La place'),'leadWeb':[],'completionMode':'open','completionRequirements':[],'consequenceReferences':[]
        },ensure_ascii=False)
    if 'npc_and_cast' in task:
        rows=request.get('currentNpcs') or []
        return json.dumps({'npcUpdates':[{'id':row.get('id'),'name':('Mira' if i==0 else 'Soren'),'role':row.get('role','Habitant'),'voice':'Distincte','hook':'Priorité propre','agenda':'Objectif distinct','secret':''} for i,row in enumerate(rows[:2])],'castNotes':['Identités distinctes'],'memorySeeds':[]},ensure_ascii=False)
    if 'opening_frame' in task:
        ref=(request.get('locationContract') or {}).get('locationRef') or {'label':place.get('name','La place')}
        return json.dumps({'locationRef':ref,'title':'Ouverture','text':'À '+ref.get('label','La place')+', deux compagnons attendent vos consignes. Ils ne parlent pas à votre place.','openingPressure':'Décidez librement.','firstChoices':['Parler','Observer','Proposer une action'],'memorySeeds':[]},ensure_ascii=False)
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
