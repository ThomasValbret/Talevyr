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
    sid, seal, calls = prepare_rich_game(engine, monkeypatch)
    _qualify_live_play(engine, sid, monkeypatch, seal, calls)


def prepare_rich_game(engine, monkeypatch, *, before_prepare=None, advance=None):
    """Reuse the actual rich preparation in native and portal integration tests.

    Callbacks let the portal drive the same scheduler, not a second fixture world.
    """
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
        if task in ('world_foundry', 'creative_critique'):
            # Exercise the real prompt builders on a counterfactual bootstrap.
            # No mutation of the actual campaign, no reliance on a known stock plot.
            probe = deepcopy(state)
            sentinel = 'LOT90_UNACCEPTED_BOOTSTRAP_SENTINEL'
            author = 'LOT90_EXPLICIT_TABLE_BRIEF'
            probe.setdefault('config', {})['prepNotes'] = author
            probe.setdefault('scene', {})['objective'] = sentinel
            probe['scene']['danger'] = sentinel
            probe.setdefault('promptDossier', {})['gmMasterPrompt'] = sentinel
            probe.setdefault('preparedScenario', {})['summary'] = sentinel
            probe['preparedScenario']['providerScenarioPlan'] = {'summary': sentinel}
            if task == 'world_foundry':
                system, user = engine._world_foundry_prompt_bundle(probe)
            else:
                system, user = engine._creative_critique_prompt_bundle(
                    probe, subject='world_foundry', draft={'factions': [FACTION]})
                assert FACTION in user
            assert sentinel not in system + user
            assert author in user
            assert 'worldAuthority' in user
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
                    payload={'npcUpdates':[{'id':n['id'],'name':n['name'],'hook':CAST,
                         'agenda':'Expliquer les usages.','secret':'Secret84_'+n['id']+'_END'}
                         for n in req['currentNpcs']],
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
        'waitForPlayers':False,'clarificationPolicy':{'enabled':False},
        'embeddingPlan':{'enabled':False,'retrievalMode':'poor_grep','topK':4}})
    sid=created['sessionId']
    if before_prepare:
        before_prepare(sid)
    def tick():
        return advance(sid) if advance else engine.advance_async_preparation_for_session(sid,execute_ready=True)
    for _ in range(24):
        summary=tick()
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
    tick()
    assert len(calls)==count
    return sid, seals[0], calls


def _qualify_live_play(engine, sid, monkeypatch, seal, preparation_calls):
    """Continue the exact prepared game through native actions and save/load."""
    from branch_demo.table_round import hearers
    from branch_demo.world_campaign_layers import reusable_world_document, world_content_fingerprint
    from branch_demo.world_prep_contract import accepted_scenario_document
    from branch_demo.role_context import build_role_context, format_role_context_for_prompt
    engine.advance_lobby_phase(sid,manager_code='MJ83',phase='ready_check')
    engine.advance_lobby_phase(sid,manager_code='MJ83',phase='in_play')
    state=engine._load_session_state(sid)
    assert state['lobby']['phase']=='in_play'
    player=state['actors']['humans'][0]
    pid=player['id']
    local=set(hearers(state,pid))
    candidates=[n for n in state['actors']['npcs'] if n['id'] in local and n.get('providerNpcHook')==CAST]
    assert candidates, {'player':(player.get('currentLocationId'),player.get('currentLocation')),
                        'cast':[(n.get('id'),n.get('currentLocationId'),n.get('currentLocation'))
                                for n in state['actors']['npcs'] if n.get('providerNpcHook')==CAST],
                        'hearers':sorted(local)}
    npc=candidates[0]
    nid=npc['id']
    other_secrets=[n['providerSecret'] for n in state['actors']['npcs']
                   if n['id']!=nid and n.get('providerSecret','').startswith('Secret84_')]
    assert other_secrets
    prompts=[]
    gm_reply='Le registre commun a été créé après une longue grève. Les artisans vous laissent découvrir leurs activités sans imposer de mission.'
    npc_reply='Je peux vous expliquer les usages du registre, sans vous demander de prendre parti.'
    resumed_reply='Le registre reste disponible à la consultation. Vous êtes libre de poursuivre votre visite.'
    def live_response(state, *, role, cfg, system_prompt, user_prompt, **kwargs):
        prompts.append((role,user_prompt))
        if role=='gm_presenter':
            assert FACTION in user_prompt and HISTORY in user_prompt and HOOK in user_prompt
            assert PLAN in user_prompt and seal in user_prompt
            return {'text':gm_reply}
        assert role=='npc_director',role
        assert CAST in user_prompt and 'Expliquer les usages.' in user_prompt
        assert npc['providerSecret'] in user_prompt
        assert all(secret not in user_prompt for secret in other_secrets)
        assert 'Accepted world authority (GM backstage' not in user_prompt
        number=sum(r=='npc_director' for r,_ in prompts)
        # Force the normal response validator to exercise the retry prompt.
        return {'text': '' if number==1 else npc_reply if number==2 else resumed_reply}
    monkeypatch.setattr(engine,'_call_provider_with_runtime_cfg',live_response)
    def utterance(session,text,target=''):
        payload={'actorId':pid,'text':text,'expressionClass':'roleplay_utterance'}
        if target:payload['addressedToActorId']=target
        result=engine.submit_action(session,payload)['state']
        assert result['lastResolution']['phase']=='utterance',result['lastResolution']
        return result
    state=utterance(sid,'Je regarde autour de moi. Quelle est la situation ?')
    assert any(gm_reply in h.get('text','') for h in state['history'])
    state=utterance(sid,'Bonjour, comment fonctionnent vos ateliers ?',nid)
    assert any(npc_reply in h.get('text','') and h.get('type')=='npc' for h in state['history'])
    assert [r for r,_ in prompts]==['gm_presenter','npc_director','npc_director']
    assert any(e.get('kind')=='character_reply' and npc_reply in e.get('summary','')
               for e in state['canonicalTimeline']['events'])
    engine.save_game_session(sid,slot_name='creative84')
    resumed=engine.load_game_slot(sid,slot_name='creative84')
    rsid=resumed['sessionId']
    restored=resumed['state']
    assert world_content_fingerprint(reusable_world_document(restored))==seal
    assert accepted_scenario_document(restored)['openSituation']['premise']==PLAN
    assert any(npc_reply in h.get('text','') for h in restored['history'])
    state=utterance(rsid,'Merci. Puis-je continuer ma visite ?',nid)
    assert any(resumed_reply in h.get('text','') for h in state['history'])
    assert world_content_fingerprint(reusable_world_document(state))==seal
    assert len(preparation_calls)==5
    assert [r for r,_ in prompts]==['gm_presenter','npc_director','npc_director','npc_director']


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


def test_creative_prompt_serializes_without_conditional_imports():
    from branch_demo.role_context import format_role_context_for_prompt
    gm = format_role_context_for_prompt({
        'role': 'gm_presenter',
        'creativeWorldAuthority': {'history': [{'label': HISTORY}]},
        'creativeOpenSituation': {'premise': PLAN},
    })
    assert HISTORY in gm and PLAN in gm
    npc = format_role_context_for_prompt({
        'role': 'npc_director',
        'ownCreativeCast': {'providerNpcHook': CAST},
        'historicalActorGuard': {'era': 'contemporary'},
    })
    assert CAST in npc and 'contemporary' in npc
    assert HISTORY not in npc and PLAN not in npc


def test_financed_preparation_context_admits_whole_threads_within_wire_bound():
    from branch_demo.preparation_context_budget import serialize, wire_bytes, TARGET_WIRE_BYTES
    from branch_demo.causal_narrative import thread_connections
    from beta.finance import bound

    def thread(i):
        # Each thread is a connected chain with exact typed facts and refs.
        return {'id': f't{i}', 'anchorFactId': f'f{i}',
                'anchorPlaceIds': ['p'], 'facts': [
                    {'id': f'f{i}', 'state': {'label': 'économie ' * 850}},
                    {'id': f'g{i}', 'state': {'value': 23}}],
                'causalEdges': [{'from': f'f{i}', 'to': f'g{i}'}],
                'localContextNotCausalProof': [{'id': f'l{i}', 'state': {'label': 'détail ' * 500}}]}

    threads = [thread(i) for i in range(7)]
    original = {'task': 'scenario', 'causalThreads': threads,
                'threadConnections': thread_connections(threads),
                'generationContext': {'worldAuthority': {'baselineFingerprint': 'seal',
                    'history': [{'label': 'Histoire acceptée'}]}, 'rules': {'id': 'r'}},
                'economicOverview': {'facts': [{'id': 'e', 'values': {'stock': 31}}]},
                'world': {'places': [{'id': 'p'}]},
                'requiredJsonShape': {'openSituation': {}},
                'historicalContext': {'claims': [{'id': 'h', 'status': 'documented'}]}}
    before = deepcopy(original)
    assert wire_bytes('s', json.dumps(original, ensure_ascii=False)) > 64000
    text = serialize('s', original, controlled=True)
    admitted = json.loads(text)
    assert wire_bytes('s', text) <= TARGET_WIRE_BYTES
    bound({'model': 'gpt-6-luna', 'messages': [{'role': 'system', 'content': 's'},
        {'role': 'user', 'content': text}], 'service_tier': 'flex',
        'reasoning_effort': 'none', 'max_completion_tokens': 4096, 'stream': False})
    kept = admitted['causalThreads']
    assert 0 < len(kept) < len(threads)
    assert kept[0]['id'] == 't0'
    assert admitted['threadConnections'] == thread_connections(kept)
    for row in kept:
        source = next(t for t in threads if t['id'] == row['id'])
        assert row['facts'] == source['facts'] and row['causalEdges'] == source['causalEdges']
    for key in ('generationContext', 'economicOverview', 'world', 'requiredJsonShape', 'historicalContext'):
        assert admitted[key] == before[key]
    assert original == before

    # Later roles retain explicitly accepted threads even if ranked last.
    follow = {'causalHandoff': {'threads': threads, 'selection': {'selectedIds': ['t6']},
              'openSituation': {'handles': [{'threadId': 't6'}]}},
              'generationContext': original['generationContext']}
    after = json.loads(serialize('s', follow, controlled=True))
    assert {'t0', 't6'} <= {t['id'] for t in after['causalHandoff']['threads']}
    assert after['causalHandoff']['selection'] == follow['causalHandoff']['selection']
    assert after['causalHandoff']['openSituation'] == follow['causalHandoff']['openSituation']
    assert json.loads(serialize('s', original, controlled=False)) == before


def test_financed_rich_context_compacts_geography_and_connected_suffix():
    from branch_demo.preparation_context_budget import serialize, wire_bytes, TARGET_WIRE_BYTES
    from beta.finance import bound
    # Exercise the remaining overflow after optional threads have gone.
    # A geographically rich projection plus one expensive connected chain.
    route = {'id': 'r', 'fromId': 'p0', 'toId': 'p11', 'durationMinutes': 140}
    depth = {'storedSiteCount': 24, 'storedActivityCount': 24, 'storedRoutineCount': 12,
             'focusIds': ['p11'], 'regionalNetwork': {'routes': [route]},
             'locations': [{'id': f'p{i}', 'activity': {'label': 'activité ' * 850}}
                           for i in range(12)]}
    facts = [{'id': f'f{i}', 'state': {'label': 'économie ' * 850, 'stock': i}}
             for i in range(9)]
    thread = {'id': 't', 'anchorFactId': 'f0', 'anchorPlaceIds': ['p0'],
              'facts': facts, 'causalEdges': [{'from': f'f{i}', 'to': f'f{i+1}'} for i in range(8)]}
    request = {'generationContext': {'worldAuthority': {'baselineFingerprint': 'seal',
                   'history': [{'label': 'Histoire acceptée'}]}, 'geographicDepth': depth},
               'causalThreads': [thread], 'threadConnections': [],
               'world': {'places': [{'id': 'p0'}, {'id': 'p11'}]},
               'economicOverview': {'facts': [{'id': 'economic', 'values': {'stock': 31}}]}}
    before = deepcopy(request)
    raw = serialize('s', request, controlled=True)
    admitted = json.loads(raw)
    assert wire_bytes('s', raw) <= TARGET_WIRE_BYTES
    bound({'model': 'gpt-6-luna', 'messages': [{'role': 'system', 'content': 's'},
        {'role': 'user', 'content': raw}], 'service_tier': 'flex',
        'reasoning_effort': 'none', 'max_completion_tokens': 4096, 'stream': False})
    kept = admitted['generationContext']['geographicDepth']
    assert 3 <= len(kept['locations']) < 12
    assert 'p11' in {row['id'] for row in kept['locations']}
    assert kept['regionalNetwork'] == depth['regionalNetwork']
    assert kept['storedActivityCount'] == 24 and kept['storedRoutineCount'] == 12
    chain = admitted['causalThreads'][0]
    assert 1 <= len(chain['facts']) < len(facts)
    assert chain['facts'] == facts[:len(chain['facts'])]
    assert chain['causalEdges'] == thread['causalEdges'][:len(chain['facts'])-1]
    assert admitted['generationContext']['worldAuthority'] == before['generationContext']['worldAuthority']
    assert admitted['economicOverview'] == before['economicOverview']
    assert request == before

    # A selected binding is not shortened even if the request must fail closed.
    protected = {'causalHandoff': {'threads': [thread], 'selection': {'selectedIds': ['t']}}}
    assert json.loads(serialize('s', protected, controlled=True))['causalHandoff']['threads'][0]['facts'] == facts


def test_financed_live_gm_context_keeps_authority_and_ranked_routes(monkeypatch):
    from branch_demo.role_context import format_role_context_for_prompt
    from branch_demo.preparation_context_budget import wire_bytes
    from beta.finance import bound
    monkeypatch.setenv('TALEVYR_PROVIDER_SOCKET', '/unused-synthetic-test.sock')
    route = lambda i: {'id': f'route{i}', 'name': f'Lieu {i}', 'accessible': True,
                       'durationMinutes': 140+i, 'path': ['origin', f'route{i}'],
                       'waypoints': [{'id': f'waypoint{i}', 'name': 'échange ' * 850}]}
    packet = {'role': 'gm_presenter',
              'creativeWorldAuthority': {'baselineFingerprint': 'seal', 'history': [{'label': HISTORY}]},
              'creativeOpenSituation': {'premise': PLAN},
              'campaignCommitments': [{'terms': 'Revenir avant minuit', 'status': 'accepted'}],
              'localTravel': {'originId': 'origin', 'regionalDestinations': [route(i) for i in range(12)],
                              'destinations': []},
              'historicalActorGuard': {'era': 'industrial'}}
    before = deepcopy(packet)
    prefix='Speech/action text: Où allons-nous ?\\n'
    suffix='Authoritative rules. Answer the question first.'
    text = format_role_context_for_prompt(packet, system_prompt='s', prefix=prefix, suffix=suffix)
    assert wire_bytes('s', prefix+text+suffix) <= 58000
    assert HISTORY in text and PLAN in text and 'Revenir avant minuit' in text
    assert 'route0' in text and 'waypoint0' in text and 'route11' not in text
    assert 'omission is not proof of absence' in text
    bound({'model': 'gpt-6-luna', 'messages': [{'role': 'system','content':'s'},
        {'role': 'user','content':prefix+text+suffix}], 'service_tier':'flex',
        'reasoning_effort':'none','max_completion_tokens':720,'stream':False})
    assert packet == before


def test_generated_authoring_discards_preview_frame_but_preserves_author_choices():
    from branch_demo.narrative_focus import authoring_request
    state = {'config': {'scenarioMode': 'generate', '_authoredActorIds': ['a']}}
    payload = {'campaignFrame': {'accepted': {'components': {'world': {'id': 'w'}, 'scenario': {'title': 'PREVIEW'}},
                                               'locations': [{'id': 'p', 'name': 'Lieu'}]},
                                 'characters': [{'id': 'a', 'biography': 'AUTHORED', 'build': {}},
                                                {'id': 'b', 'biography': 'PREVIEW', 'build': {'bond': 'PREVIEW'}}]},
               'requiredJsonShape': {}, 'hardConstraints': [], 'partyContract': {}, 'charactersToPrepare': []}
    before = deepcopy(payload)
    result = authoring_request(state, payload)
    assert 'PREVIEW' not in json.dumps(result)
    assert result['campaignFrame']['characters'][0]['biography'] == 'AUTHORED'
    assert result['campaignFrame']['accepted']['locations'] == payload['campaignFrame']['accepted']['locations']
    assert payload == before
    assert authoring_request({'config': {'scenarioMode': 'library'}}, payload) == payload


def test_idle_refresh_cannot_overwrite_a_committed_reply(tmp_path, monkeypatch):
    """Deterministic interleaving: the read finishes after the command writes."""
    _fresh_client(tmp_path)
    from branch_demo import engine
    from db import sessions
    from db.database import get_db
    monkeypatch.setattr(engine, 'start_async_preparation_worker', lambda *_: None)
    sid = engine.create_game_session({
        'campaignName': 'Snapshot race 96', 'humanPlayers': 1, 'aiPlayers': 0,
        'gmMode': 'human_gm', 'stagedLaunch': False, 'language': 'fr',
        'provider': 'ollama', 'model': '', 'seed': 96,
        # Explicit library fixtures, not a fallback for an unspecified world.
        'worldId': 'velvet_nocturne_court', 'rulesetId': 'gothic_hunger_d10',
        'castId': 'velvet_coterie', 'scenarioId': 'the_blood_ledger',
        'scenarioMode': 'library',
    })['sessionId']
    state = engine._load_session_state(sid)
    state.setdefault('lobby', {})['phase'] = 'in_play'
    sessions.update_session_workspace_state(sid, json.dumps(state))
    marker = 'Réponse du MJ enregistrée pendant la lecture.'
    ticked = []

    def concurrent_commit(old, *, reason):
        assert reason == 'session_read'
        ticked.append(reason)
        fresh = deepcopy(old)
        fresh['history'].append(engine._history_event('gm', 'MJ', marker))
        sessions.update_session_workspace_state(sid, json.dumps(fresh))
        conn = get_db()
        try:
            conn.execute('UPDATE sessions SET revision = revision + 1 WHERE id = ?', (sid,))
            conn.commit()
        finally:
            conn.close()
        # The reader still holds the pre-command snapshot and wants to save it.
        old['staleReadMarker'] = True
        return True

    monkeypatch.setattr(engine, '_tick_async_preparation_state', lambda *_: False)
    monkeypatch.setattr(engine, '_tick_turn_compute_pipeline', concurrent_commit)
    view = engine.get_game_session(sid)
    persisted = engine._load_session_state(sid)
    assert ticked == ['session_read']
    assert any(e.get('text') == marker for e in persisted['history'])
    assert any(e.get('text') == marker for e in view['state']['history'])
    assert 'staleReadMarker' not in persisted
    assert view['authority']['revision'] == sessions.get_session(sid)['revision']


def test_read_during_active_command_does_not_advance_workspace(tmp_path, monkeypatch):
    _fresh_client(tmp_path)
    from branch_demo import engine
    from db import sessions
    from db.database import get_db
    monkeypatch.setattr(engine, 'start_async_preparation_worker', lambda *_: None)
    sid = engine.create_game_session({
        'campaignName': 'Active command 96', 'humanPlayers': 1, 'aiPlayers': 0,
        'gmMode': 'human_gm', 'stagedLaunch': False, 'language': 'fr',
        'provider': 'ollama', 'model': '', 'seed': 97,
        # Explicit library fixtures, not a fallback for an unspecified world.
        'worldId': 'velvet_nocturne_court', 'rulesetId': 'gothic_hunger_d10',
        'castId': 'velvet_coterie', 'scenarioId': 'the_blood_ledger',
        'scenarioMode': 'library',
    })['sessionId']
    state = engine._load_session_state(sid)
    state.setdefault('lobby', {})['phase'] = 'in_play'
    sessions.update_session_workspace_state(sid, json.dumps(state))
    old = sessions.get_session(sid)
    conn = get_db()
    try:
        conn.execute("UPDATE sessions SET active_command_id = 'gm-in-flight' WHERE id = ?", (sid,))
        conn.commit()
    finally:
        conn.close()
    def forbidden(*args, **kwargs):
        raise AssertionError('A passive read advanced an active command')
    monkeypatch.setattr(engine, '_tick_async_preparation_state', forbidden)
    monkeypatch.setattr(engine, '_tick_turn_compute_pipeline', forbidden)
    view = engine.get_game_session(sid)
    assert view['authority']['activeCommandId'] == 'gm-in-flight'
    assert sessions.get_session(sid)['workspace_state'] == old['workspace_state']
    assert not sessions.update_idle_session_snapshot(
        sid, '{}', expected_workspace_state=old['workspace_state'],
        expected_revision=old['revision'])
    # An intermediate provider snapshot can change without a revision change.
    conn = get_db()
    try:
        conn.execute("UPDATE sessions SET active_command_id = NULL, workspace_state = ? WHERE id = ?",
                     (json.dumps({**state, 'streamMarker': 'new'}), sid))
        conn.commit()
    finally:
        conn.close()
    assert not sessions.update_idle_session_snapshot(
        sid, '{}', expected_workspace_state=old['workspace_state'],
        expected_revision=old['revision'])
    current = sessions.get_session(sid)
    assert sessions.update_idle_session_snapshot(
        sid, current['workspace_state'], expected_workspace_state=current['workspace_state'],
        expected_revision=current['revision'])
