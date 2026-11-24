import json,fcntl,os
from pathlib import Path
from beta import provider_transport as transport
from branch_demo.regie import utc
FIXTURE=Path('/opt/talevyr-operations/lot17-private-verification-611e40a-reconciled/responses.json')
COUNT=Path('/var/lib/talevyr-lot17/stage/control/private-verification-reconciled-real-count.json')
data=json.loads(FIXTURE.read_text());original_execute=transport.execute;original_send=transport.send_once

def one_send(payload,secret,timeout):
    with COUNT.open('r+') as f:
        fcntl.flock(f,fcntl.LOCK_EX);v=json.load(f)
        if v['sends']>=1:raise RuntimeError('Vérification terminée: un seul envoi réel autorisé; aucune relance.')
        v.update(sends=1,startedUtc=utc());f.seek(0);json.dump(v,f);f.truncate();f.flush();os.fsync(f.fileno())
    return original_send(payload,secret,timeout)

def execute(context,payload,sender=None):
    if context.get('party')!=data['party']:return original_execute(context,payload,sender)
    phase=context.get('phase')
    if phase in ('scenario_plan','npc_and_cast','opening_frame'):
        try:p=json.loads(payload['messages'][-1]['content'])
        except ValueError:p={}
        content='OK' if 'validation' in context.get('step','') or 'validation' in context.get('command','') else json.dumps(data['responses'][phase],ensure_ascii=False)
        def replay(request,secret,timeout):
            return {'id':'simulation17-capture-'+phase,'model':request['model'],'service_tier':request.get('service_tier','default'),'choices':[{'index':0,'message':{'role':'assistant','content':content},'finish_reason':'stop'}],'usage':{'prompt_tokens':0,'completion_tokens':0,'prompt_tokens_details':{'cached_tokens':0}},'_talevyr_simulation':True}
        return original_execute(context,payload,replay)
    if phase!='gm_presenter':raise RuntimeError('Cette vérification ne finance qu’un envoi réel MJ, sans fonction auxiliaire.')
    return original_execute(context,payload,one_send)
transport.execute=execute
app=transport.app
