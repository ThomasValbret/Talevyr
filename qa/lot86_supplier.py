"""Hosted-CI-only upstream double for the actual private financed transport.

No fallback to a remote sender, no key probe, no engine patch. The production
transport authenticates, reserves, engages, prices, persists and rechecks.
Only the external response is scripted, from the received prompt contract.
"""
import hashlib
import json
import os
from pathlib import Path
import uuid

assert os.environ.get('GITHUB_ACTIONS')=='true'
assert os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
assert os.environ.get('TALEVYR_LOT86_SYNTHETIC')=='1'
ROOT=Path(os.environ['TALEVYR_BETA_ROOT']).resolve()
assert ROOT.name=='control' and ROOT.parent.name.startswith('talevyr73-')
assert ROOT.parent.parent==Path('/tmp')
from beta import provider_transport

FACTION='Collectif du registre des Rives'
HISTORY='Les artisans ont créé un registre commun après une longue grève.'
HOOK='Les visiteurs peuvent consulter le registre commun sur demande.'
PLAN='Les ateliers proposent une journée de travail et de discussion.'
CAST='Le témoin accueille les visiteurs et explique les usages du registre.'
GM_FIRST='Le registre commun a été créé après une longue grève. Les ateliers sont ouverts aux visiteurs qui souhaitent comprendre les échanges.'
GM_RESUME='La consultation du registre reste possible. Les artisans poursuivent leurs activités et vous laissent choisir la suite.'
NPC_LINE='Je peux vous expliquer les usages du registre commun. Vous êtes libre de poursuivre votre visite.'
SECRET_PREFIX='LOT86_PRIVATE_CAST_'

def _assert_world(ctx):
    auth=ctx['worldAuthority']
    assert auth['stage']=='accepted_world' and auth['baselineFingerprint']
    assert FACTION in {r['name'] for r in auth['institutions']}
    assert HISTORY in {r['label'] for r in auth['history']}
    assert HOOK in {r['text'] for r in auth['pressures']}
    assert auth['physicalEnvironment']['value']=='terrestrial'
    return auth['baselineFingerprint']

def answer(user):
    if user.startswith('Provider validation probe.'):
        return 'validation','Les artisans ouvrent leur atelier aux voyageurs.',None
    if '[CLARITY_GATE_SINGLE_PASS]' in user:
        text=user.split('\nInput:\n',1)[1].split('\nReturn JSON only:',1)[0].strip()
        return 'clarification',json.dumps({'status':'clear','confidence':1.0,
             'reason':'La demande est explicite.','canonical_intent':text,'question':''},ensure_ascii=False),None
    if user.startswith('Critique and revise '):
        assert FACTION in user
        ctx=json.loads(user.split('ACCEPTED_GENERATION_CONTEXT_JSON:\n',1)[1].split('\nPROPOSAL_JSON:',1)[0])
        assert ctx['worldAuthority']['stage']=='selected_pack'
        result={'revisedSummary':'Le registre rend les échanges discutables sans imposer un conflit.',
                'strengths':['Des intérêts distincts'],'risks':['Ne pas présumer un accord'],
                'revisedHooks':[HOOK],'keepInvariants':['Le milieu est terrestre.']}
        return 'creative_critique',json.dumps(result,ensure_ascii=False),None
    try:req=json.loads(user)
    except ValueError:req={}
    task=req.get('task','') if isinstance(req,dict) else ''
    seal=None
    if task=='enrich_world_foundry_for_launch_preparation':
        auth=req['generationContext']['worldAuthority']
        assert auth['stage']=='selected_pack'
        assert auth['physicalEnvironment']['value']=='terrestrial'
        assert auth['physicalEnvironment']['tier']=='author'
        result={'pillars':['Les métiers organisent les échanges.'],'invariants':['Le milieu est terrestre.'],
            'factions':[{'name':FACTION,'agenda':'Partager le registre.','pressure':'Les usages divergent.'}],
            'geography':[{'name':auth['startingLocations'][0],'physicalEnvironment':'terrestrial','hydrology':{'present':False}}],
            'historyBeats':[HISTORY],'improvisationHooks':['Des voisins discutent du travail.'],
            'contradictionsToWatch':['Ne pas confondre proposition et engagement.']}
        phase='world_foundry'
    elif task=='enrich_or_replace_scenario_plan_for_launch_preparation':
        seal=_assert_world(req['generationContext'])
        handles=[]
        for activity,profile in req['activityContract']['profiles'].items():
            for channel in profile['channels'][:2]:
                ident=activity+'_'+channel
                handles.append({'id':ident,'activity':activity,'channel':channel,'threadId':'','factIds':[],
                    'placeId':req['world']['places'][0]['id'],'offer':'Possibilité '+ident,
                    'possibleChange':'Accord éventuel '+ident})
        result={'title':'Journée des ateliers','summary':PLAN,
                'objective':'Découvrir les usages du registre.','openingPressure':'Une invitation.',
                'causalThreadIds':[],'openSituation':{'premise':PLAN,'handles':handles,'ifIgnored':'Le travail continue.'}}
        phase='scenario_plan'
    elif task=='refine_npc_and_cast_for_launch_preparation':
        seal=_assert_world(req['generationContext'])
        assert req['providerScenarioPlan']['summary']==PLAN
        result={'npcUpdates':[{'id':n['id'],'name':n['name'],'hook':CAST,
                 'agenda':'Expliquer les usages.','secret':SECRET_PREFIX+n['id']+'_END'}
                 for n in req['currentNpcs']],
                'castNotes':[CAST],'memorySeeds':['Le registre peut être consulté.']}
        phase='npc_and_cast'
    elif task=='write_opening_frame_for_launch_preparation':
        seal=_assert_world(req['generationContext'])
        assert req['providerScenarioPlan']['summary']==PLAN
        assert CAST in json.dumps(req['providerNpcCast'],ensure_ascii=False)
        ref=req['locationContract']['locationRef']
        binding=next(b for b in req['canonicalOpeningLocations'] if b['frameLocationRef']['id']==ref['id'])
        pcs={p['id'] for p in req['campaignFrame']['characters']}
        result={'locationRef':ref,'title':'La journée commence',
                'text':'Les portes de l’atelier sont ouvertes. Plusieurs personnes discutent des travaux à venir et prennent le temps de vous accueillir. Vous pouvez observer les lieux ou engager une conversation sans obligation.',
                'openingPressure':'Une invitation à découvrir les activités.',
                'firstChoices':['Observer les ateliers','Parler aux habitants'],
                'initialPositions':[{'actorId':p['id'],'locationRef':binding['frameLocationRef']}
                    for p in req['presenceContract']['actors'] if p['id'] in pcs]}
        phase='opening_frame'
    elif 'Role context: npc_director' in user:
        assert CAST in user and SECRET_PREFIX in user
        return 'npc_director',NPC_LINE,None
    elif 'Role context: gm_presenter' in user:
        assert FACTION in user and HISTORY in user and HOOK in user and PLAN in user
        # The current contribution precedes the history in this prompt.
        current=user.split('Speech/action text:',1)[-1].split('\nAddressed to:',1)[0]
        return 'gm_presenter',GM_RESUME if 'reprendre la visite' in current else GM_FIRST,None
    else:
        raise AssertionError('Unsupported supplier request (no fallback)')
    return phase,json.dumps(result,ensure_ascii=False),seal

def send_once(payload,secret,timeout):
    assert secret.startswith('SYNTHETIC-LOT86-'),'Synthetic credential only'
    assert payload.get('stream') is False
    user='\n'.join(m['content'] for m in payload['messages'] if m.get('role')=='user')
    try:
        phase,text,seal=answer(user)
    except Exception as exc:
        # The real transport records an uncertain attempt, as it should.
        # Report only the fixture source line and exception class, not payload.
        import traceback
        frame=traceback.extract_tb(exc.__traceback__)[-1]
        print('LOT86 supplier diagnostic:',type(exc).__name__+':','line',frame.lineno,flush=True)
        with (ROOT/'lot86-errors.jsonl').open('a') as f:
            f.write(json.dumps({'exception':type(exc).__name__,'line':frame.lineno})+'\n')
        raise
    # Synthetic token measurements, explicitly not a provider bill.
    inp=max(1,len(json.dumps(payload,ensure_ascii=False).encode())//4)
    out=max(1,len(text.encode())//4)
    usage={'prompt_tokens':inp,'completion_tokens':out,'total_tokens':inp+out,'prompt_tokens_details':{'cached_tokens':0}}
    response={'id':'SIMULATED-LOT86-'+uuid.uuid4().hex,'object':'chat.completion',
              'model':payload['model'],'service_tier':payload['service_tier'],
              'choices':[{'index':0,'message':{'role':'assistant','content':text},'finish_reason':'stop'}],
              'usage':usage,'_talevyr_simulation':True}
    with (ROOT/'lot86-supplier.jsonl').open('a') as f:
        f.write(json.dumps({'phase':phase,'seal':seal,'requestSha256':hashlib.sha256(user.encode()).hexdigest(),
                            'responseId':response['id'],'usage':usage,'simulation':True,
                            'wireBytes':len(json.dumps(payload).encode('utf-8'))})+'\n')
    return response

# Instrument only the hosted synthetic runner, delegating all admission to
# the unmodified production guard. Never output prompt contents or IDs.
from beta import finance
from fastapi import HTTPException
_real_bound=finance.bound

def observed_bound(payload):
    try:
        return _real_bound(payload)
    except HTTPException:
        user='\n'.join(m['content'] for m in payload.get('messages',[]) if m.get('role')=='user')
        try: request=json.loads(user)
        except ValueError: request={}
        def sizes(row):
            return {k:len(json.dumps(v).encode('utf-8')) for k,v in row.items()} if isinstance(row,dict) else {}
        diagnostic={'wireBytes':len(json.dumps(payload).encode('utf-8')),
            'outputTokens':payload.get('max_completion_tokens'),
            'systemBytes':sum(len(json.dumps(m['content']).encode('utf-8')) for m in payload.get('messages',[]) if m.get('role')=='system'),
            'sections':sizes(request),
            'nested':{k:sizes(request.get(k)) for k in ('generationContext','campaignFrame','world','causalHandoff','providerScenarioPlan','providerNpcCast')}}
        print('LOT86 supplier diagnostic:',json.dumps(diagnostic),flush=True)
        with (ROOT/'lot86-bound.jsonl').open('a') as f:
            f.write(json.dumps(diagnostic)+'\n')
        raise

finance.bound=observed_bound
provider_transport.send_once=send_once
app=provider_transport.app
