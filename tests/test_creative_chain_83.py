"""Lot83: real native scheduler with deterministic provider responses.

The separate Chromium workflow remains the cumulative portal/play/restore
qualification. Only the provider response boundary is replaced here.
"""
import json
from copy import deepcopy
from test_v132_runtime_rules_kernel import _fresh_client

FACTION='Collectif des ateliers du Levant'
HISTORY='Les artisans ont créé un registre commun après une longue grève.'
HOOK='Les artisans ouvrent leur registre aux visiteurs sur demande.'
PLAN='Les ateliers proposent une journée de travail et de discussion.'
CAST='Le témoin accueille les visiteurs sans imposer de mission.'
OPENING='Les portes de l’atelier sont ouvertes. Plusieurs personnes discutent des travaux à venir et prennent le temps de vous accueillir. Vous pouvez observer les lieux ou engager une conversation sans obligation.'

def test_rich_creation_chain(tmp_path,monkeypatch):
    _fresh_client(tmp_path)
    from branch_demo import engine
    from branch_demo.world_studio import generate_world_frame
    from branch_demo.world_prep_contract import accepted_world_document, accepted_scenario_document
    from branch_demo.world_campaign_layers import reusable_world_document,world_content_fingerprint
    from branch_demo.local_travel import _index,_resolve
    from branch_demo.creation_handoff import generation_context
    monkeypatch.setattr(engine,'start_async_preparation_worker',lambda *_:None)
    calls=[]
    seals=[]
    def response(**kw):
        task=kw['task_id']
        state=kw['state']
        calls.append(task)
        if task=='creative_critique':
            raw=kw['user_prompt']
            assert FACTION in raw
            ctx=json.loads(raw.split('ACCEPTED_GENERATION_CONTEXT_JSON:\n',1)[1].split('\nPROPOSAL_JSON:',1)[0])
            assert ctx['worldAuthority']['stage']=='selected_pack'
            payload={'revisedSummary':'Le registre rend les échanges discutables sans imposer un conflit.',
                     'strengths':['Des intérêts distincts'],'risks':['Ne pas présumer un accord'],
                     'revisedHooks':[HOOK],'keepInvariants':['Le milieu est terrestre.']}
        else:
            req=json.loads(kw['user_prompt'])
            ctx=req['generationContext']
            assert ctx['worldAuthority']['physicalEnvironment']['value']=='terrestrial'
            if task=='world_foundry':
                assert ctx['worldAuthority']['stage']=='selected_pack'
                assert ctx['worldAuthority']['physicalEnvironment']['tier']=='author'
                place=ctx['worldAuthority']['startingLocations'][0]
                payload={'pillars':['Les métiers organisent les échanges.'],'invariants':['Le milieu est terrestre.'],
                    'factions':[{'name':FACTION,'agenda':'Partager le registre.','pressure':'Les usages divergent.'}],
                    'geography':[{'name':place,'physicalEnvironment':'terrestrial','hydrology':{'present':False}}],
                    'historyBeats':[HISTORY],'improvisationHooks':['Des voisins discutent du travail.'],
                    'contradictionsToWatch':['Ne pas confondre proposition et engagement.']}
            else:
                auth=ctx['worldAuthority']
                assert auth['stage']=='accepted_world' and auth['baselineFingerprint']
                seals.append(auth['baselineFingerprint'])
                assert FACTION in {p['name'] for p in auth['institutions']}
                assert HISTORY in {p['label'] for p in auth['history']}
                assert HOOK in {p['text'] for p in auth['pressures']}
                assert ctx['geographicDepth']['storedActivityCount']>0
                assert ctx['geographicDepth']['storedRoutineCount']>0
                assert ctx['geographicDepth']['regionalNetwork']['storedRouteCount']>0
                if task=='scenario_plan':
                    place=req['world']['places'][0]['id']
                    handles=[]
                    for activity,profile in req['activityContract']['profiles'].items():
                        for channel in profile['channels'][:2]:
                            ident=activity+'_'+channel
                            handles.append({'id':ident,'activity':activity,'channel':channel,'threadId':'',
                                'factIds':[],'placeId':place,'offer':'Possibilité '+ident,
                                'possibleChange':'Accord éventuel '+ident})
                    payload={'title':'Journée des ateliers','summary':PLAN,
                         'objective':'Découvrir les usages du registre.','openingPressure':'Une invitation.',
                         'causalThreadIds':[],'openSituation':{'premise':PLAN,'handles':handles,'ifIgnored':'Le travail continue.'}}
                elif task=='npc_and_cast':
                    assert req['providerScenarioPlan']['summary']==PLAN
                    assert req['causalHandoff']['openSituation']['premise']==PLAN
                    npc=req['currentNpcs'][0]
                    payload={'npcUpdates':[{'id':npc['id'],'name':npc['name'],'hook':CAST,'agenda':'Expliquer les usages.'}],
                             'castNotes':[CAST],'memorySeeds':['Le registre peut être consulté.']}
                elif task=='opening_frame':
                    assert req['providerScenarioPlan']['summary']==PLAN
                    assert CAST in json.dumps(req['providerNpcCast'],ensure_ascii=False)
                    assert req['canonicalOpeningLocations']
                    binding=next(b for b in req['canonicalOpeningLocations']
                            if b['frameLocationRef']['id']==req['locationContract']['locationRef']['id'])
                    payload={'locationRef':req['locationContract']['locationRef'],
                             'title':'La journée commence','text':OPENING,
                             'openingPressure':'Une invitation à découvrir les activités.',
                             'firstChoices':['Observer les ateliers','Parler aux habitants'],
                             'initialPositions':[{'actorId':p['id'],'locationRef':binding['frameLocationRef']}
                                  for p in req['presenceContract']['actors']
                                  if p['id'] in {a['id'] for bucket in ('humans','aiPlayers') for a in state['actors'][bucket]}]}
                else:
                    raise AssertionError('Unexpected provider task '+task)
        return {'text':json.dumps(payload,ensure_ascii=False)}
    monkeypatch.setattr(engine,'_call_chat_provider_with_budget',response)
    generated=generate_world_frame({'seed':75,'genre':'realistic','era':'contemporary',
        'physicalEnvironment':'terrestrial','complexityLevel':'medium','language':'fr'})
    created=engine.create_game_session({'campaignName':'Ateliers83','customWorld':generated['record'],
        'scenarioMode':'generate','gameTypes':['social','exploration'],'gmMode':'ai_gm',
        'humanPlayers':2,'aiPlayers':0,'npcEnabled':True,'npcDensity':'normal','stagedLaunch':True,
        'provider':'ollama','model':'scripted-83','providerValidationOk':True,
        'generationCostPolicy':{'profile':'rich'},'language':'fr','seed':75,
        'managerCode':'MJ83','joinCode':'JOIN83','asyncPreparationSpeed':'visible',
        'embeddingPlan':{'enabled':False,'retrievalMode':'poor_grep','topK':4}})
    sid=created['sessionId']
    for _ in range(24):
        summary=engine.advance_async_preparation_for_session(sid,execute_ready=True)
        state=engine._load_session_state(sid)
        failed={k:v.get('failureReason') for k,v in state['asyncPreparation']['tasks'].items() if v['status']=='failed'}
        assert not failed,failed
        if summary['status']=='done':
            break
    else:
        raise AssertionError('Rich preparation did not finish')
    assert calls==['world_foundry','creative_critique','scenario_plan','npc_and_cast','opening_frame'],calls
    assert len(set(seals))==1
    assert state['openingSceneFrame']['text']==OPENING
    world=accepted_world_document(state)
    assert accepted_scenario_document(state)['openSituation']['premise']==PLAN
    assert any(p.get('providerNpcHook')==CAST for p in state['actors']['npcs'])
    places,_=_index(world)
    for p in state['actors']['humans']:
        assert p['currentLocationId']==_resolve(places,p['currentLocation'])
        assert p['currentLocationId'] in places
    assert world_content_fingerprint(reusable_world_document(state))==seals[0]
    restored=json.loads(json.dumps(state))
    assert generation_context(restored)['worldAuthority']['baselineFingerprint']==seals[0]
    assert accepted_scenario_document(restored)==accepted_scenario_document(state)
    count=len(calls)
    engine.advance_async_preparation_for_session(sid,execute_ready=True)
    assert len(calls)==count

def test_invalid_opening_place_does_not_apply_partial_batch():
    from test_geographic_depth_75 import prepared
    from branch_demo.opening_presence import apply_initial_positions
    import pytest
    world=prepared()
    place=world['places'][0]
    state={'lobby':{'phase':'ready_check'},'actors':{'humans':[{'id':'a'},{'id':'b'}]},
           'campaignFrame':{'locations':[{'id':'frame-a','name':place['name']},
                                         {'id':'frame-b','name':'Un lieu non établi'}]},
           'worldPrep':{'reusableWorld':deepcopy(world),'acceptedWorld':deepcopy(world)}}
    before=deepcopy(state)
    with pytest.raises(ValueError,match='géographie canonique'):
        apply_initial_positions(state,[{'actorId':'a','locationRef':{'id':'frame-a'}},
                                       {'actorId':'b','locationRef':{'id':'frame-b'}}])
    assert state==before


def test_world_authority_preserves_mixed_history_formats_without_mutation():
    from branch_demo.creation_handoff import world_authority
    world={'worldId':'world','categories':{'history':{'entries':[
        {'kind':'founding','age':'old era','text':'Studio founding','impact':'law'},
        {'id':'hist-1','label':'Foundry event','source':'provider_world_foundry'},
        'Legacy event',
        {'id':'empty'},
    ]}}}
    before=deepcopy(world)
    rows=world_authority({},world)['history']
    assert [row['label'] for row in rows]==['Foundry event','Studio founding','Legacy event']
    assert rows[0]['id']=='hist-1' and rows[0]['source']=='provider_world_foundry'
    assert rows[1]['age']=='old era' and rows[1]['impact']=='law'
    assert world==before
