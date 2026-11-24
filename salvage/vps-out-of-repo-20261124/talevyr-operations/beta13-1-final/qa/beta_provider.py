"""Explicit synthetic-space supplier double. Does not replace authority, rules or persistence."""
import json

def provider(**kw):
    try:p=json.loads(kw['user_prompt'])
    except ValueError:p={}
    task=p.get('task','')
    if 'enrich_or_replace' in task:r={'title':'Un signal à comprendre','summary':'Le signal de la tour est interrompu. Les habitants souhaitent comprendre la cause.','fronts':[{'name':'Veilleurs','pressure':'nuit'}],'beats':[{'label':'Observer','purpose':'chercher une cause'}],'memorySeeds':['Le signal est interrompu.']}
    elif 'refine_npc_and_cast' in task:r={'npcUpdates':[],'castNotes':['Distribution acceptée conservée.'],'memorySeeds':[]}
    elif 'write_opening_frame' in task:
        ref=p['locationContract']['locationRef'];r={'title':'Le signal','locationRef':ref,'text':f"À {ref['label']}, votre groupe rencontre les veilleurs. Le signal de la tour est interrompu et la nuit approche. Vous pouvez vous reposer avant le départ, observer les alentours ou poser une question sans décider pour les autres.",'firstChoices':['Se reposer','Observer'],'openingPressure':'La nuit approche.','memorySeeds':[]}
    else:return {'text':'SIMULATION : les personnages prennent le temps de retrouver leur souffle.','provider':kw.get('provider'),'model':kw.get('model')}
    return {'text':json.dumps(r,ensure_ascii=False),'provider':kw.get('provider'),'model':kw.get('model')}
