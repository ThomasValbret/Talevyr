from __future__ import annotations

from types import SimpleNamespace

from branch_demo.campaign_studio import _situation_patterns
from branch_demo.canonical_consequences import apply_canonical_consequence
from branch_demo import engine
from branch_demo.engine import _build_opening_scene_frame, _conversation_recent_lines, _prepare_scenario_state
from branch_demo.scene_affordances import build_living_campaign_prompt_frame
from branch_demo.temporal_memory import append_canonical_event, canonical_temporal_prompt_frame


def _state() -> dict:
    return {
        'meta': {'language': 'fr', 'generationCostProfile': 'balanced'},
        'config': {'language': 'fr', 'behaviorPolicy': {'gmTurnPipeline': 'direct'}},
        'scene': {
            'id': 'scene_relay',
            'location': 'Relais Nacre',
            'objective': 'Comprendre qui a déplacé les journaux du relais.',
            'danger': 'Le réseau conserve des traces d’accès contradictoires.',
            'status': 'active',
        },
        'content': {'world': {'title': 'Voidfront Mesh'}},
        'automaticGameGeneration': {'completeMinimum': True},
        'preparedScenario': {
            'scenarioAxes': {'skeletonType': 'investigation'},
            'tableStyleProfile': {'mode': 'mystery_pressure'},
            'situationPatterns': [
                {'id': 'material_trace', 'conflict': 'La trace relie deux relais sans désigner son auteur.', 'stakes': 'préserver la preuve', 'pressure': 'les journaux sont purgés', 'approaches': 'expertise ou témoin', 'possibleResolutionShape': 'preuve partielle'},
                {'id': 'contested_access', 'conflict': 'Deux autorités revendiquent les droits sur le journal.', 'stakes': 'preuve et légitimité', 'pressure': 'une demande publique fige la version officielle', 'approaches': 'négocier ou demander un mandat', 'possibleResolutionShape': 'accès ou dette'},
            ],
            'fronts': [{'name': 'Consortium', 'drive': 'protéger sa licence', 'pressure': 'contrôler les journaux'}],
            'leadWeb': [],
        },
        'actors': {
            'humans': [
                {
                    'id': 'seat_a', 'name': 'Ilex', 'type': 'human', 'role': 'technicienne',
                    'biography': 'Ilex a maintenu les relais de la bordure.',
                    'rulesSheet': {'skills': [
                        {'id': 'investigation', 'name': 'Investigation', 'value': 4},
                        {'id': 'stealth', 'name': 'Discrétion', 'value': 1},
                    ]},
                    'inventory': [{'name': 'Terminal de terrain'}],
                    'stats': {'wits': 2},
                },
                {'id': 'seat_b', 'name': 'Nera', 'type': 'human', 'role': 'messagère', 'rulesSheet': {'skills': []}, 'inventory': []},
            ],
            'aiPlayers': [{'id': 'companion', 'name': 'Cinder-Loop', 'type': 'ai', 'privateObjective': 'Protéger les habitants du relais.'}],
            'npcs': [{'id': 'witness', 'name': 'Toma', 'type': 'npc', 'currentLocation': 'Relais Nacre', 'privateObjective': 'Garder son poste.'}],
        },
        'history': [],
        'canonicalTimeline': {'events': [], 'nextSeq': 1},
        'canonicalFacts': {'facts': {}},
        'actorBeliefRuntime': {'actors': {}},
        'worldContinuityRuntime': {
            'sceneLedger': [
                {'sceneId': 'prior', 'objective': 'Récupérer le registre avant la purge.', 'danger': 'Les accès disparaissent.'},
            ],
        },
    }


def test_living_campaign_frame_binds_style_sheet_history_and_player_choice() -> None:
    state = _state()
    actor = state['actors']['humans'][0]
    before = build_living_campaign_prompt_frame(state, actor=actor, action_text='Je compare les empreintes des deux relais.')
    assert 'mystery_pressure' in before
    assert 'material_trace' in before and 'contested_access' in before
    assert 'Investigation 4' in before and 'Terminal de terrain' in before
    assert 'Récupérer le registre avant la purge' in before
    assert 'Toma: Garder son poste' in before and 'Consortium: goal=protéger sa licence' in before
    assert 'Je compare les empreintes des deux relais' in before
    assert 'do not interrupt a useful conversation' in before.lower()

    apply_canonical_consequence(
        state,
        family='commitment',
        consequence_id='ilex-promised-local-copy',
        actor_id='seat_a',
        data={'promisorActorId': 'seat_a', 'beneficiaryActorIds': ['witness'], 'text': 'Remettre une copie locale à Toma avant de quitter le relais.', 'status': 'active'},
        summary='Ilex promet une copie locale à Toma.',
        visibility='actors',
        visible_actor_ids=['seat_a'],
        source='player_resolved_commitment',
    )
    after = build_living_campaign_prompt_frame(state, actor=actor, action_text='Je compare les empreintes des deux relais.')
    assert 'Remettre une copie locale à Toma' in after
    assert after != before


def test_sheet_lived_fact_and_player_decision_each_change_live_gm_context() -> None:
    state = _state()
    actor = state['actors']['humans'][0]
    action = 'Je vérifie discrètement le relais avant de parler au témoin.'
    baseline = build_living_campaign_prompt_frame(state, actor=actor, action_text=action)

    skilled_actor = {**actor, 'rulesSheet': {'skills': [{'name': 'Discrétion', 'value': 5}]}}
    skilled = build_living_campaign_prompt_frame(state, actor=skilled_actor, action_text=action)
    assert 'Discrétion 5' in skilled and skilled != baseline

    apply_canonical_consequence(
        state, family='clue', consequence_id='north-relay-copy', actor_id='seat_a',
        data={'text': 'Ilex a déjà vérifié une copie locale derrière le relais nord.', 'status': 'established'},
        summary='Ilex a vérifié une copie locale derrière le relais nord.',
        visibility='actors', visible_actor_ids=['seat_a'], source='player_resolved_clue',
    )
    lived = build_living_campaign_prompt_frame(state, actor=actor, action_text=action)
    assert 'copie locale derrière le relais nord' in lived and lived != baseline

    decided = build_living_campaign_prompt_frame(state, actor=actor, action_text='Je parle d’abord à Toma et lui promets une copie vérifiée.')
    assert 'Je parle d’abord à Toma' in decided and decided != lived


def test_investigation_and_social_intrigue_use_distinct_situation_dynamics_on_same_world() -> None:
    world = {'name': 'Relais Nacre', 'landmark': 'la salle de routage'}
    faction = {'name': 'Consortium des relais'}
    investigation = _situation_patterns(skeleton='investigation', visible_hook='les journaux divergent', stakes='la preuve', faction=faction, region=world, style_mode='mystery_pressure')
    intrigue = _situation_patterns(skeleton='investigation', visible_hook='les journaux divergent', stakes='la preuve', faction=faction, region=world, style_mode='intrigue_web')
    assert len(investigation) >= 5 and len(intrigue) >= 5
    assert {row['id'] for row in investigation}.isdisjoint({row['id'] for row in intrigue})
    assert any('témoin' in row['conflict'].lower() or 'preuve' in row['stakes'].lower() for row in investigation)
    assert any('promesse' in row['conflict'].lower() or 'réputation' in row['stakes'].lower() for row in intrigue)
    assert all({'conflict', 'stakes', 'pressure', 'approaches', 'possibleResolutionShape'} <= row.keys() for row in investigation + intrigue)


def test_prepared_openings_choose_seeded_entry_and_open_more_than_one_approach() -> None:
    campaign_foundry = {
        'openingVariations': ['Un relais attend une décision.'],
        'fronts': [{'name': 'La régie', 'drive': 'protéger sa licence'}],
        'entryFrames': [
            {'kind': 'witness', 'site': 'Salle de routage', 'playerFacingFrame': 'Une opératrice compare deux journaux incompatibles.'},
            {'kind': 'access', 'site': 'Quai orbital', 'playerFacingFrame': 'Un courtier propose un accès avec des conditions encore ouvertes.'},
            {'kind': 'trace', 'site': 'Atelier froid', 'playerFacingFrame': 'Une soudure récente contredit le journal officiel.'},
        ],
        'leadWeb': [
            {'playerView': 'Une opératrice compare deux journaux incompatibles.'},
            {'playerView': 'Un courtier propose un accès avec des conditions encore ouvertes.'},
        ],
        'tableStyleProfile': {'mode': 'mystery_pressure'},
        'situationPatterns': [{'id': 'material_trace', 'conflict': 'contradiction locale'}],
    }
    scenario = SimpleNamespace(game={'campaignFoundry': campaign_foundry, 'opening': 'Un relais attend une décision.'})
    world = SimpleNamespace(game={'worldFoundry': {}})
    frames = [_prepare_scenario_state(world_pack=world, scenario_pack=scenario, seed=seed) for seed in range(12)]
    assert len({row['selectedEntryFrame']['site'] for row in frames}) >= 2
    assert all(row['situationPatterns'][0]['id'] == 'material_trace' for row in frames)
    frame = _build_opening_scene_frame(
        language='fr', world=None, scenario=None,
        scene={'location': 'Relais Nacre', 'objective': 'Comprendre les journaux', 'danger': 'Le relais purge les copies.'},
        prepared_scenario=frames[0], seed=7,
    )
    assert 'enquête avance' in frame['text']
    assert len(frame['availableApproaches']) >= 2
    assert 'Ce ne sont pas les seules façons' in frame['text']


def test_private_canonical_knowledge_and_recent_messages_are_actor_scoped() -> None:
    state = _state()
    append_canonical_event(
        state,
        kind='private_observation',
        summary='Ilex a trouvé une copie cachée derrière le relais nord.',
        visibility='actors',
        visible_actor_ids=['seat_a'],
        source='private_test_fact',
        facts=[{'key': 'private.copy', 'value': 'copie derrière le relais nord', 'label': 'Copie cachée', 'visibility': 'actors', 'visibleActorIds': ['seat_a']}],
    )
    private_line = {'type': 'private', 'speaker': 'MJ', 'text': 'Tu as vu la copie cachée derrière le relais nord.', 'visibility': 'actors', 'actorIds': ['seat_a']}
    shared_line = {'type': 'gm', 'speaker': 'MJ', 'text': 'Le relais garde une salle froide.', 'visibility': 'shared'}
    state['history'] = [shared_line, private_line]
    prompt_a = canonical_temporal_prompt_frame(state, actor_id='seat_a')
    prompt_b = canonical_temporal_prompt_frame(state, actor_id='seat_b')
    assert 'copie cachée' in prompt_a.lower()
    assert 'copie cachée' not in prompt_b.lower()
    assert 'copie cachée' in _conversation_recent_lines(state, actor_id='seat_a')
    assert 'copie cachée' not in _conversation_recent_lines(state, actor_id='seat_b')
    assert 'salle froide' in _conversation_recent_lines(state, actor_id='seat_b')

    resolution = engine.TurnResolution('conversation', None, 0, 0, 'shared', 'Answer the player.')
    prompt_a = engine._llm_user_prompt(
        state, actor=state['actors']['humans'][0], actor_name='Ilex',
        action_text='Que sais-je de la copie cachée ?', resolution=resolution,
    )
    prompt_b = engine._llm_user_prompt(
        state, actor=state['actors']['humans'][1], actor_name='Nera',
        action_text='Que sais-je du relais ?', resolution=resolution,
    )
    assert 'copie cachée derrière le relais nord' in prompt_a
    assert 'copie cachée derrière le relais nord' not in prompt_b


def test_live_turn_priority_frame_keeps_language_negation_roll_and_actor_scope_last():
    state = _state()
    actor = state['actors']['humans'][1]
    append_canonical_event(
        state, kind='private_observation', summary='Ilex a vu le code 741 derrière le panneau.',
        visibility='actors', visible_actor_ids=['seat_a'], source='private_test',
        facts=[{'key': 'private.code', 'value': '741 derrière le panneau', 'visibility': 'actors', 'visibleActorIds': ['seat_a']}],
    )
    resolution = engine.TurnResolution(
        'skill_check', {'ruleCheckProposal': {'actionLabel': 'Observer', 'baseModifier': 4,
            'situationalModifier': 1, 'formula': 'd20 + 5', 'difficulty': 14}},
        1, 0, 'success', 'Repère la trace sans ouvrir le journal.',
    )
    action = 'Je regarde la console, sans ouvrir ni modifier les journaux.'
    frame = engine._live_turn_priority_context(
        state, actor=actor, actor_name='Nera', action_text=action, resolution=resolution,
    )
    tail = frame[-8200:]
    assert 'Langue de la table: French' in tail
    assert action in tail and 'sans ouvrir ni modifier' in tail
    assert 'd20 + 5 contre difficulté 14' in tail
    assert 'Issue mécanique validée: success' in tail
    assert '741 derrière le panneau' not in frame


def test_companion_prompt_uses_only_its_view_and_keeps_latest_public_stimulus(monkeypatch):
    state = _state()
    actor = state['actors']['aiPlayers'][0]
    actor.update({'role': 'scout', 'secret': 'Cinder secret authorized only to Cinder.'})
    append_canonical_event(
        state, kind='private_observation', summary='Ilex détient le code privé ZQ-741.',
        visibility='actors', visible_actor_ids=['seat_a'], source='private_test_fact',
        facts=[{'key':'private.code','value':'ZQ-741','visibility':'actors','visibleActorIds':['seat_a']}],
    )
    state['history'] = [
        {'type':'player','speaker':'Ilex','text':'Je compare les horodatages sans ouvrir le registre.','visibility':'shared'},
        {'type':'gm','speaker':'MJ','text':'Deux relais ont émis le même signal à une minute d’écart.','visibility':'shared'},
    ]
    captured = {}
    monkeypatch.setattr(engine, '_role_runtime_cfg', lambda state, role: {'provider':'openai','model':'gpt-6-luna'})
    monkeypatch.setattr(engine, '_actor_rag_context', lambda state, actor: {'summaryText':''})
    def fake_attempt(state, *, role, system_prompt, user_prompt, **kwargs):
        captured.update({'role':role,'system':system_prompt,'user':user_prompt})
        return {'ok':True,'text':'Cinder-Loop vérifie le relais voisin.'}
    monkeypatch.setattr(engine, '_attempt_role_text_with_fault_containment', fake_attempt)
    engine._auto_text_for_actor(state, actor)
    prompt = captured['system'] + '\n' + captured['user']
    assert captured['role']=='companion_director'
    assert 'Je compare les horodatages sans ouvrir le registre.' in prompt
    assert 'Deux relais ont émis le même signal' in prompt
    assert 'Cinder secret authorized only to Cinder' in prompt
    assert 'ZQ-741' not in prompt
    assert 'French' in prompt
