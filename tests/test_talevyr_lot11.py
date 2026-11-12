"""Regressions from the real lot-10 session and the narrative design review.

Provider replies are controlled adversarial inputs, not a claim about LLM quality.
Run separately: the legacy DB fixture owns a global temporary database.
"""
import json
from copy import deepcopy
import pytest
from test_talevyr_lot5_integration import game
from branch_demo import engine
from branch_demo.narrative_focus import authoring_request, generation_brief, replace_generated_plan, repeated_reply
from branch_demo.generation_cost import reserve_generation_call, normalize_generation_cost_policy
from branch_demo.provider_effect_runtime import provider_effect_command_scope
from branch_demo.runtime_fault_containment import validate_role_output


def scenario():
    return {'title': 'La fête des ateliers', 'summary': 'Deux ateliers veulent partager une machine pour préparer une fête publique.',
            'hiddenTruth': 'La machine appartient aux deux ateliers ; leurs calendriers ont été établis séparément.',
            'objective': 'Décider comment aider les ateliers à préparer leur fête.', 'openingLocation': 'Place des verriers',
            'openingPressure': 'Une répétition publique commence après le déjeuner.',
            'fronts': [{'name': 'Verriers', 'pressure': 'proposer un partage du temps'}],
            'beats': [{'label': 'Calendriers', 'purpose': 'comparer les besoins et choisir une organisation'}],
            'leadWeb': [{'id': 'calendrier', 'playerView': 'Le calendrier des verriers réserve la machine le matin.', 'hiddenMeaning': 'Deux réservations se superposent.'},
                        {'id': 'partage', 'playerView': 'La responsable propose de partager les outils.', 'hiddenMeaning': 'Elle accepte de négocier.'}]}


def test_generated_plan_replaces_old_fiction_but_preserves_mechanics(game):
    _, sid = game; state = engine._load_session_state(sid)
    before = deepcopy(state['actors']['humans'][0]['rulesSheet'])
    state['preparedScenario'].update(hiddenTruth='OLD_SECRET', leadWeb=[{'playerView':'OLD_LEAD'}],
                                    fronts=[{'name':'OLD_FRONT'}], beatSeedKit={'opening':'OLD_OPENING'})
    state['openingSceneFrame']['text'] = 'OLD_OPENING'
    state['actors']['humans'][0]['currentLocation'] = state['scene']['location']
    plan = engine._normalize_provider_scenario_plan(scenario())
    replace_generated_plan(state, plan)
    engine._merge_provider_scenario_plan(state['preparedScenario'], plan)
    serialized = json.dumps({k:state['preparedScenario'].get(k) for k in ('hiddenTruth','leadWeb','fronts','beatSeedKit','hiddenArchitecture')})
    assert 'OLD_' not in serialized
    assert state['scene']['location'] == 'Place des verriers'
    assert state['actors']['humans'][0]['rulesSheet'] == before
    assert state['actors']['humans'][0]['scenarioBond']['publicBrief'] == scenario()['summary']
    assert state['preparedScenario']['activeFront']['name'] == 'Verriers'
    assert state['canonicalFacts']['facts']['scene.location']['value'] == 'Place des verriers'
    assert state['actors']['humans'][0]['currentLocation'] == 'Place des verriers'
    _, opening_request = engine._opening_frame_provider_prompt_bundle(state)
    assert 'OLD_OPENING' not in opening_request
    assert 'OLD_OPENING' not in json.dumps(state['worldMemory'])


def test_incomplete_new_scenario_cannot_partly_overwrite_old_state(game):
    _, sid = game; state = engine._load_session_state(sid); before = deepcopy(state)
    bad = scenario(); bad['leadWeb'] = []
    with pytest.raises(ValueError):
        replace_generated_plan(state, engine._normalize_provider_scenario_plan(bad))
    assert state == before


def test_selected_authored_scenario_is_not_replaced(game):
    _, sid = game; state = engine._load_session_state(sid); state['config']['scenarioMode'] = 'existing'
    before = deepcopy(state)
    replace_generated_plan(state, engine._normalize_provider_scenario_plan(scenario()))
    assert state == before


def test_generated_plan_cannot_rewrite_a_started_game(game):
    _, sid = game; state = engine._load_session_state(sid); state['lobby']['phase'] = 'in_play'
    before = deepcopy(state)
    with pytest.raises(ValueError): replace_generated_plan(state, engine._normalize_provider_scenario_plan(scenario()))
    assert state == before


def test_provider_plan_branch_applies_new_scenario_and_survives_reload(game, monkeypatch):
    _, sid = game; state = engine._load_session_state(sid)
    state['config']['gmMode'] = 'ai_gm'; state['provider'] = {'provider':'openai','model':'test','validationOk':True}
    state['config']['generationCostPolicy'] = normalize_generation_cost_policy(None); state.pop('generationCostRuntime',None)
    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', lambda **kw: {'text':json.dumps(scenario())})
    result = engine._apply_provider_scenario_plan_branch(state)
    assert result['status'] == 'provider_enriched'
    engine._sessions_api().update_session_workspace_state(sid, json.dumps(state))
    saved = engine.get_game_session(sid)['state']
    assert saved['preparedScenario']['hiddenTruth'] == scenario()['hiddenTruth']
    assert saved['scene']['location'] == 'Place des verriers'
    assert saved['preparedScenario']['activeFront']['name'] == 'Verriers'


@pytest.mark.parametrize('text', ['Avec mes outils, je teste l’engrenage.', 'Bram, je te donne mon outil.', 'Je prends le document posé devant moi.'])
def test_physical_actions_are_not_lost_in_conversation(text):
    assert engine._classify_player_expression(text=text, explicit_expression_class='roleplay_utterance') == 'declared_intent'


@pytest.mark.parametrize('text', ['Je demande si je prends ce document.', 'Je ne prends pas le document.', '« Je prends le document demain », dis-je.'])
def test_speech_about_an_action_is_not_the_action(text):
    assert engine._classify_player_expression(text=text, explicit_expression_class='roleplay_utterance') == 'roleplay_utterance'


def test_companion_search_description_cannot_become_persuasion(game, monkeypatch):
    _, sid = game; state = engine._load_session_state(sid); actor = state['actors']['aiPlayers'][0]
    monkeypatch.setattr(engine, 'rule_system_contract', lambda _: {'mode':'structured','actionCatalog':[1]})
    monkeypatch.setattr(engine, '_runtime_turn_state', lambda _: {'actors':{actor['id']:{'currentLegalActionIds':['search','parley']}}})
    result = engine._parse_structured_ai_turn_choice(state, actor, 'ACTION: parley TARGET: none TEXT: Sable scrute la halle à la recherche d’un indice.')
    assert result['actionId'] == 'search' and result['targetActorId'] == ''


def test_preparation_changes_require_reading_and_confirming_the_new_biography(game):
    from branch_demo.play_contracts import apply_character_briefs
    _, sid = game; state = engine._load_session_state(sid); actor = state['actors']['humans'][0]
    state['config']['imposedCharacters'] = True
    state['tableSync']['seatClaims'] = [{'seatId':'human-seat','actorId':actor['id']}]
    state['lobby']['ready'] = {'human-seat':True}
    row={'id':actor['id'],'biography':LONG_DIALOGUE,'motivation':'Retrouver les outils de ma sœur.'}
    apply_character_briefs(state,[row])
    assert not state['lobby']['ready']['human-seat']
    state['lobby']['ready']['human-seat'] = True
    apply_character_briefs(state,[row])
    assert state['lobby']['ready']['human-seat']


def test_generation_prompt_no_longer_conditions_new_story_on_bootstrap_hook(game):
    _, sid = game; state = engine._load_session_state(sid)
    state['content']['scenario']['summary'] = 'OLD_BOOTSTRAP_HOOK'
    state['preparedScenario']['opening'] = 'OLD_BOOTSTRAP_HOOK'
    for bucket in state['actors'].values():
        for actor in bucket:
            actor['biography'] = 'OLD_BOOTSTRAP_HOOK'
            actor['scenarioBond']['publicBrief'] = 'OLD_BOOTSTRAP_HOOK'
    _, prompt = engine._scenario_provider_prompt_bundle(state)
    data = json.loads(prompt)
    assert len(prompt) <= 7500
    assert 'localCompiledSeed' not in data
    assert 'OLD_BOOTSTRAP_HOOK' not in json.dumps(data)
    assert data['creativeBrief']['openingStyle']
    assert 'hiddenTruth' in data['requiredJsonShape'] and 'leadWeb' in data['requiredJsonShape']
    assert 'objective' in data['requiredJsonShape'] and 'openingLocation' in data['requiredJsonShape']
    assert data['partyContract']['mechanicalRoster']
    assert len(data['hardConstraints']) <= 6


def test_player_written_biography_is_an_authoring_constraint(game):
    _, sid = game; state = engine._load_session_state(sid)
    actor = state['actors']['humans'][0]
    state['tableSync']['seatClaims'] = [{'seatId':'owner', 'actorId':actor['id']}]
    state['lobby']['bioNotes'] = {'owner':'Je suis venue retrouver ma sœur après notre dernière expédition.'}
    _, prompt = engine._scenario_provider_prompt_bundle(state)
    assert json.loads(prompt)['playerAuthoredBiographies'] == [
        {'id':actor['id'], 'biography':state['lobby']['bioNotes']['owner']}]


def test_diversity_briefs_change_multiple_dimensions_and_are_reproducible():
    rows = [generation_brief({'seed': i, 'config': {'openingStyle': 'social'}}) for i in range(100)]
    assert len({json.dumps(row, sort_keys=True) for row in rows}) >= 95
    for key in ('centralActivity','socialStructure','uncertainty','initialRole','choiceCost'):
        assert len({row[key] for row in rows}) >= 4
    assert rows[17] == generation_brief({'seed': 17, 'config': {'openingStyle': 'social'}})
    assert all(row['openingStyle'] == 'social' for row in rows)


def test_direct_gm_context_has_no_rotating_pressure_or_mandatory_hook(game):
    _, sid = game; state = engine._load_session_state(sid); actor = state['actors']['humans'][0]
    actor['biography'] = 'BIOGRAPHIE_DISTINCTE'; actor['privateObjective'] = 'BUT_PERSONNEL_DISTINCT'
    state['gmPrepRuntime'] = {'priorityDetails': ['FORCED_PRESSURE'], 'sceneType':'conflict'}
    state['preparedScenario']['leadWeb'] = [{'id':'irrelevant','playerView':'Un convoi de minerai attend au port.'}]
    result = engine._llm_user_prompt(state, actor=actor, actor_name=actor['name'], action_text='Bonjour, comment allez-vous ?',
                                    resolution=engine.TurnResolution('freeform',None,0,0,'freeform','Une salutation.'))
    for marker in ('Hidden prep (compact)', 'Ludic quality frame:', 'frontPulse=', 'FORCED_PRESSURE', 'Un convoi de minerai'):
        assert marker not in result
    assert 'BIOGRAPHIE_DISTINCTE' in result and 'BUT_PERSONNEL_DISTINCT' in result
    assert '"relevantPreparedMaterial": []' in result


LONG_DIALOGUE = ('Je connais surtout les moteurs des barges. J’ai travaillé avec les verriers pendant plusieurs années et je voudrais retrouver les outils que ma sœur leur avait prêtés. '
                 'Je peux venir examiner la porte avec toi, mais je préfère commencer par les charnières : leur usure nous dira si quelqu’un est passé récemment. Est-ce que tu as une lampe ?')


def test_realistic_companion_reply_over_260_characters_is_accepted(game, monkeypatch):
    _, sid = game; state = engine._load_session_state(sid)
    monkeypatch.setattr(engine, '_available_role_runtime_candidates', lambda *_: [{'provider':'test','model':'test'}])
    monkeypatch.setattr(engine, '_call_provider_with_runtime_cfg', lambda *a,**k: {'text': LONG_DIALOGUE})
    reply = engine._role_conversation_line_if_available(state, role='companion_director', system_prompt='Personnage',
                user_prompt='Quelle est ta spécialité ?', retry_prompt='Réponds brièvement.')
    assert len(LONG_DIALOGUE) > 260 and reply['ok'] and reply['text'] == LONG_DIALOGUE
    assert not validate_role_output('companion_director', 'x' * 901, conversation=True)['ok']
    assert not validate_role_output('companion_director', LONG_DIALOGUE)['ok']  # action shape unchanged


def test_substantial_near_duplicate_is_rejected_but_short_answers_are_allowed():
    assert repeated_reply(LONG_DIALOGUE, [LONG_DIALOGUE])
    assert repeated_reply(LONG_DIALOGUE.replace('Je connais surtout', 'Je connais bien'), [LONG_DIALOGUE])
    assert not repeated_reply('Oui, je viens.', ['Oui, je viens.'])
    assert not repeated_reply('La clef appartient à la gardienne du bâtiment. Elle peut nous ouvrir la porte demain matin si nous revenons avec les papiers nécessaires.', [LONG_DIALOGUE])


def test_gm_duplicate_is_retried_before_display(game, monkeypatch):
    _, sid = game; state = engine._load_session_state(sid)
    old = 'La gardienne vous ouvre la porte du bâtiment et vous indique le bureau où le registre peut être consulté librement.'
    fresh = 'Dans le registre, vous trouvez le numéro du colis et la signature du transporteur. La date de livraison est celle que vous attendiez.'
    state['history'] = [engine._history_event('gm','MJ',old,source='director_stack:openai')]
    replies = iter([old, fresh]); calls=[]
    monkeypatch.setattr(engine, '_available_role_runtime_candidates', lambda *_: [{'provider':'test','model':'test'}])
    def provider(*a,**k): calls.append(k); return {'text':next(replies)}
    monkeypatch.setattr(engine, '_call_provider_with_runtime_cfg', provider)
    result = engine._attempt_role_text_with_fault_containment(state, role='gm_presenter', system_prompt='MJ',
                        user_prompt='Je consulte le registre.', simplified_prompt='Réponds à cette recherche.')
    assert result['ok'] and result['text'] == fresh and len(calls) == 2


def test_free_conversations_do_not_exhaust_an_unadvanced_combat_round():
    state = {'config':{}, 'scene':{'flowMode':'free'}, 'turn':0}
    for i in range(60):
        with provider_effect_command_scope(session_id='table', command_id=f'speech-{i}', command_type='message'):
            result = reserve_generation_call(state, phase='live', role='companion_director', requested_tokens=360)
            assert result['allowed'], result
    assert state['turn'] == 0 and state['generationCostRuntime']['live']['calls'] == 60


def test_retries_in_one_command_still_share_bounded_budget():
    state = {'config':{}, 'scene':{'flowMode':'free'}, 'turn':0}
    with provider_effect_command_scope(session_id='table', command_id='same-request', command_type='action'):
        rows = [reserve_generation_call(state, phase='live', role='gm_presenter', requested_tokens=720) for _ in range(8)]
    assert rows[0]['allowed'] and not rows[-1]['allowed']
    assert len({row['turnKey'] for row in rows}) == 1


def test_pregame_default_can_complete_three_required_tasks(game):
    _, sid = game; state = engine._load_session_state(sid)
    state['config']['generationCostPolicy'] = normalize_generation_cost_policy(None)
    state.pop('generationCostRuntime', None)
    for task in ('scenario_plan','npc_and_cast','opening_frame'):
        budget = engine._provider_call_budget(state, task_id=task, cfg={'provider':'openai'})
        if task == 'scenario_plan': assert budget['maxTokens'] == 4096
        assert reserve_generation_call(state, phase='preGame', task_id=task, requested_tokens=budget['maxTokens'])['allowed']

    local_scenario_budget = engine._provider_call_budget(state, task_id='scenario_plan', cfg={'provider':'ollama','model':'qwen3:0.6b'})
    assert local_scenario_budget['maxTokens'] == 4096


def test_budget_exhaustion_is_recoverable_not_fake_completed_opening(game):
    _, sid = game; state = engine._load_session_state(sid)
    state['config']['gmMode'] = 'ai_gm'; state['provider']={'provider':'openai','model':'test','validationOk':True}
    state['config']['generationCostPolicy'] = normalize_generation_cost_policy({'preGame':{'maxCalls':1}})
    state['generationCostRuntime'] = {'version':'generation_cost_runtime_v2','preGame':{'calls':1,'requestedTokens':900}}
    result = engine._apply_provider_opening_frame_branch(state)
    assert result['status'] == 'failed_recoverable'


def test_opening_rebuild_keeps_provider_authored_text(game, monkeypatch):
    _, sid = game; state = engine._load_session_state(sid)
    state['config']['gmMode'] = 'ai_gm'; state['provider']={'provider':'openai','model':'test','validationOk':True}
    state['config']['generationCostPolicy'] = normalize_generation_cost_policy(None); state.pop('generationCostRuntime',None)
    state['preparedScenario']['onboardingFrame']={'text':'GENERIC_OLD_OPENING'}
    authored = 'Les verriers vous attendent sur la place pour préparer la fête. Leur responsable vous montre la machine commune et les deux calendriers qui se chevauchent.'
    monkeypatch.setattr(engine, '_call_chat_provider_with_budget', lambda **kw: {'text':json.dumps({'text':authored,'firstChoices':['Comparer les calendriers']})})
    result = engine._apply_provider_opening_frame_branch(state)
    assert result['status'] == 'provider_enriched'
    rebuilt = engine._build_opening_scene_frame(language='fr',world=None,scenario=None,scene=state['scene'],prepared_scenario=state['preparedScenario'])
    assert rebuilt['text'] == authored
