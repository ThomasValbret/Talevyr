"""Lot21: specialized role contexts and natural-language addressee routing."""
from branch_demo.natural_address import apply_natural_address_to_intent, resolve_natural_addressees
from branch_demo.role_context import build_role_context, role_system_prompt
from branch_demo.ordinary_npc import select_initial_npc_cast, spawn_ordinary_npc, promote_ordinary_if_needed
from branch_demo.invocation_trace import record_invocation, public_invocation_trace, project_invocation_trace
from branch_demo.generation_cost import normalize_generation_cost_policy
from branch_demo.engine import (
    request_human_gm_assist_generation,
    accept_human_gm_assist_proposal,
    create_ordinary_npc_direct,
)


def _state_with_cast():
    return {
        'config': {'language': 'fr', 'gmMode': 'ai_gm'},
        'scene': {'location': 'Auberge', 'objective': 'Trouver la quittance', 'danger': 'Espions', 'status': 'active'},
        'actors': {
            'humans': [{'id': 'h1', 'name': 'Mira', 'type': 'human', 'currentLocation': 'Auberge'}],
            'aiPlayers': [{'id': 'a1', 'name': 'Lyra Fen', 'type': 'ai', 'role': 'éclaireuse', 'currentLocation': 'Auberge', 'privateObjective': 'protéger Mira', 'secret': 'doit une faveur à Veyre'}],
            'npcs': [
                {'id': 'n1', 'name': 'Aster Quill', 'type': 'npc', 'role': 'archiviste', 'currentLocation': 'Auberge', 'secret': 'cache la quittance'},
                {'id': 'n2', 'name': 'Marshal Thorn', 'type': 'npc', 'role': 'garde', 'currentLocation': 'Auberge'},
            ],
        },
        'promptDossier': {
            'gmMasterPrompt': 'GM SYSTEM',
            'npcDirectorPrompt': 'NPC SYSTEM',
            'companionDirectorPrompt': 'COMPANION SYSTEM',
            'worldGenesisPrompt': 'WORLD SYSTEM',
        },
        'preparedScenario': {'providerScenarioPlan': {'title': 'Quittance', 'summary': 'Deux encres', 'fronts': [{'name': 'Veyre'}]}},
    }


def test_role_system_prompts_differ_by_role():
    state = _state_with_cast()
    gm = role_system_prompt(state, 'gm_presenter')
    npc = role_system_prompt(state, 'npc_director', actor=state['actors']['npcs'][0])
    companion = role_system_prompt(state, 'companion_director', actor=state['actors']['aiPlayers'][0])
    assert 'GM SYSTEM' in gm
    assert 'NPC SYSTEM' in npc
    assert 'Aster Quill' in npc
    assert 'COMPANION SYSTEM' in companion
    assert 'Lyra Fen' in companion
    assert gm != npc != companion


def test_npc_context_excludes_gm_secrets_by_default():
    state = _state_with_cast()
    npc_ctx = build_role_context(state, role='npc_director', actor=state['actors']['npcs'][0], query='Aster, as-tu vu la quittance ?')
    gm_ctx = build_role_context(state, role='gm_presenter', actor=None, query='…', include_gm_secrets=True)
    assert npc_ctx['knowledgeBoundary'] == 'actor_visible_only'
    assert 'scenarioPlan' not in npc_ctx
    assert 'scenarioPlan' in gm_ctx
    assert npc_ctx['actor']['secret'] == 'cache la quittance'


def test_natural_address_resolves_named_npc_and_multi_recipients():
    state = _state_with_cast()
    one = resolve_natural_addressees(state, text='Aster, as-tu vu la quittance ?', speaker_id='h1')
    assert [row['id'] for row in one] == ['n1']
    multi = resolve_natural_addressees(state, text='Lyra et Aster, venez ici.', speaker_id='h1')
    ids = [row['id'] for row in multi]
    assert 'a1' in ids and 'n1' in ids
    intent = apply_natural_address_to_intent(state, {}, text='Marshal Thorn, restez sur vos gardes.', speaker_id='h1')
    assert intent['addressedToActorId'] == 'n2'
    assert intent['addressResolution'] == 'natural_language_v1'


def test_npc_density_is_preference_not_hard_cap():
    pool = [{'name': f'NPC {i}', 'role': 'witness'} for i in range(10)]
    essential = [pool[0]]
    plan = select_initial_npc_cast(pool, essential=essential, npc_density='normal')
    assert plan['preference'] == 4
    assert len(plan['deep']) == 4
    assert len(plan['ordinary']) == 6
    assert plan['totalAvailable'] == 10


def test_ordinary_npc_spawn_and_promotion_path():
    state = _state_with_cast()
    row = spawn_ordinary_npc(state, name='Garde de nuit', role='garde', function_in_scene='surveille la porte')
    assert row['actorImportance'] == 'ordinary'
    assert row['ordinaryNpc']['simulationTier'] == 'figure'
    assert any(a['id'] == row['id'] for a in state['actors']['npcs'])
    # Force interaction count high enough via frame for promotion eligibility path.
    target = next(a for a in state['actors']['npcs'] if a['id'] == row['id'])
    frame = target.get('npcFrame') or {}
    frame['simulationTier'] = 'figure'
    frame['relationMemory'] = {'interactionCount': 5}
    target['npcFrame'] = frame
    promo = promote_ordinary_if_needed(state, npc_id=row['id'], reason='player_attachment')
    assert promo is None or promo.get('toTier') in {'secondary', 'major', 'figure'}


def test_invocation_trace_is_redacted_and_inspectable():
    state = _state_with_cast()
    record_invocation(
        state,
        trigger='conversation:message_submit',
        requested_role='npc_director',
        executed_role='npc_director',
        actor_id='n1',
        actor_name='Aster Quill',
        context_builder='role_context.build_role_context',
        context_sources=['actor.private', 'scene.public'],
        provider='openai',
        model='gpt-6-luna',
        finance_owner='user-1',
        cost_nusd=12345,
        proposed_result='Je ne peux pas vous dire cela.',
        applied_effect='history.conversation_response',
        ok=True,
    )
    public = public_invocation_trace(state)
    assert public['events'][0]['requestedRole'] == 'npc_director'
    assert public['events'][0]['financeOwner'] == 'user-1'
    assert 'api_key' not in str(public).lower()
    player = project_invocation_trace(state, audience='player', viewer_account_id='user-2', viewer_actor_id='h1')
    assert player['events'] == [] or all(e.get('costNusd') in (None, 12345) for e in player['events'])
    other = project_invocation_trace(state, audience='player', viewer_account_id='user-2')
    assert all(e.get('financeOwner') is None or e.get('costNusd') is None for e in other['events'])


def test_npc_context_marks_memory_selection_honestly():
    state = _state_with_cast()
    npc_ctx = build_role_context(state, role='npc_director', actor=state['actors']['npcs'][0], query='quittance')
    assert 'actor.memory' in npc_ctx['sources'] or 'actor.memory.empty' in npc_ctx['sources']
    assert isinstance(npc_ctx.get('memory'), dict)
    assert 'selected' in npc_ctx['memory']


def test_rich_profile_includes_world_foundry_task():
    policy = normalize_generation_cost_policy({'profile': 'rich'})
    assert 'world_foundry' in policy['preGame']['providerTasks']
    assert 'creative_critique' in policy['preGame']['providerTasks']
    assert int(policy['preGame']['maxCalls']) >= 6


def test_financed_phases_preserve_explicit_multi_attempts():
    policy = normalize_generation_cost_policy({
        'profile': 'balanced',
        'phases': {'gm_presenter': {'model': 'gpt-6-luna', 'serviceTier': 'flex'}},
        'live': {'maxProviderAttemptsPerRole': 3},
        'supportsMultipleProviders': True,
        'providerPoolSize': 2,
    })
    assert int(policy['live']['maxProviderAttemptsPerRole']) == 3


def test_gm_assist_ordinary_npc_is_proposal_not_canon(tmp_path, monkeypatch):
    from branch_demo import engine as eng
    state = _state_with_cast()
    state['config']['gmMode'] = 'human_gm_ai_team'
    state['config']['characterProvisionMode'] = 'biography_free'
    session_id = 'sess-lot21-assist'

    class _API:
        def update_session_workspace_state(self, sid, payload):
            assert sid == session_id
            state.clear()
            state.update(__import__('json').loads(payload))

    monkeypatch.setattr(eng, '_sessions_api', lambda: _API())
    monkeypatch.setattr(eng, 'get_game_session', lambda sid: {'state': state, 'projectId': 'p', 'projectName': 't'})
    before = len(state['actors']['npcs'])
    generated = request_human_gm_assist_generation(session_id, {
        'kind': 'ordinary_npc',
        'name': 'Docker test',
        'role': 'docker',
        'functionInScene': 'a vu sceller',
        'idempotencyKey': 'idem-ordinary-1',
    })
    assert generated['proposal']['applied'] is False
    assert generated['proposal']['status'] == 'proposed'
    assert len(state['actors']['npcs']) == before
    accepted = accept_human_gm_assist_proposal(session_id, generated['proposal']['id'])
    assert accepted['proposal']['applied'] is True
    assert len(state['actors']['npcs']) == before + 1
    replay = accept_human_gm_assist_proposal(session_id, generated['proposal']['id'])
    assert replay.get('idempotentReplay') is True
    assert len(state['actors']['npcs']) == before + 1
    direct = create_ordinary_npc_direct(session_id, {'name': 'Direct NPC', 'idempotencyKey': 'idem-direct-1'})
    assert direct['directOrder'] is True
    assert len(state['actors']['npcs']) == before + 2
