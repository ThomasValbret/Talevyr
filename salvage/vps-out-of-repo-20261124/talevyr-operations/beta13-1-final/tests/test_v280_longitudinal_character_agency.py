from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEST_DB = Path('/tmp/jdr_test_v280_longitudinal_character_agency.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)

import branch_demo.engine as engine
from branch_demo.behavior_policy import normalize_game_behavior_policy

BRAM_OBJECTIVE = 'Keep the whole group alive even if that means refusing the fastest plan.'
BRAM_SECRET = 'BRAM_SECRET_V280'
SABLE_OBJECTIVE = 'Reach the hidden archive before anyone can seal it.'
SABLE_SECRET = 'SABLE_SECRET_V280'


def _custom_session(seed: int = 27501, behavior: dict | None = None):
    payload = {
        'campaignName': f'v280 longitudinal {seed}',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'aiCharacterRoster': [
            {
                'id': 'ai_bram',
                'name': 'Bram',
                'role': 'shield-bearer',
                'voice': 'plain',
                'temperament': 'protective and skeptical of exposed plans',
                'biography': 'Bram has survived failed charges and checks exits before committing the group.',
                'privateObjective': BRAM_OBJECTIVE,
                'secret': BRAM_SECRET,
                'policy': 'shield_resist',
            },
            {
                'id': 'ai_sable',
                'name': 'Sable',
                'role': 'scout',
                'voice': 'dry',
                'temperament': 'curious and willing to split from the obvious route',
                'biography': 'Sable reads terrain quickly and dislikes waiting for consensus when a route is closing.',
                'privateObjective': SABLE_OBJECTIVE,
                'secret': SABLE_SECRET,
                'policy': 'scout_search',
            },
        ],
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': seed,
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'customPromptBundle': {'sceneStats': {'clockTarget': 12}},
    }
    if behavior is not None:
        payload['behaviorPolicy'] = behavior
    return engine.create_game_session(payload)


def _scripted_provider(calls: list[dict]):
    counters = {'Bram': 0, 'Sable': 0}

    def fake(**kwargs):
        system = str(kwargs.get('system_prompt') or '')
        prompt = str(kwargs.get('user_prompt') or '')
        calls.append({'system': system, 'user': prompt})
        if 'Return one short third-person action line' in prompt:
            actor_name = prompt.split('Actor:', 1)[1].splitlines()[0].strip()
            counters[actor_name] = counters.get(actor_name, 0) + 1
            idx = counters[actor_name]
            if actor_name == 'Bram':
                variants = [
                    'Bram refuse la charge exposée, verrouille une retraite et demande au groupe de sécuriser sa sortie.',
                    'Bram garde la porte au lieu de suivre l’élan, teste les appuis et couvre le repli possible.',
                    'Bram s’oppose encore au passage frontal, déplace sa protection vers le membre le plus isolé et tient la ligne.',
                    'Bram contourne le point de rupture, consolide une couverture et impose une voie de retour avant d’avancer.',
                    'Bram laisse Sable explorer mais reste en arrière, protège la jonction et refuse de sacrifier la retraite.',
                ]
                return {'text': variants[min(idx - 1, len(variants) - 1)], 'provider': 'qa', 'model': 'qa'}
            variants = [
                'Sable quitte l’axe frontal, gagne la galerie haute et cherche le passage vers les archives.',
                'Sable suit les marques au plafond, ignore la porte gardée et vérifie une issue latérale avant sa fermeture.',
                'Sable change d’altitude, compare les traces de poussière et poursuit la route la moins évidente vers l’archive.',
                'Sable profite du bruit ailleurs pour fouiller la coursive supérieure et marquer un accès discret.',
                'Sable s’écarte de la ligne de Bram, teste la trappe secondaire et avance vers le verrou des archives.',
            ]
            return {'text': variants[min(idx - 1, len(variants) - 1)], 'provider': 'qa', 'model': 'qa'}
        return {
            'text': 'Le MJ laisse le choix modifier la situation, applique la conséquence acquise et rend une nouvelle prise concrète à la table.',
            'provider': 'qa',
            'model': 'qa',
        }

    return fake


def test_v280_default_policy_is_independent_and_branch_faithful() -> None:
    policy = normalize_game_behavior_policy(None)
    assert policy['version'] == 'game_behavior_policy_v3'
    assert policy['adjudicationMode'] == 'narrative_first'
    assert policy['companionAgencyMode'] == 'independent_character'
    assert policy['companionDiversityGuard'] is True
    assert policy['backgroundActorEffects'] == 'turn_owned_only'
    assert policy['gmBranchPolicy'] == 'follow_player_branch'
    assert policy['gmFailurePolicy'] == 'commit_consequence'


def test_v280_custom_roster_preserves_behavioral_identity_and_redacts_it_from_other_seats() -> None:
    created = _custom_session()
    state = created['state']
    bram, sable = state['actors']['aiPlayers']

    assert bram['biography'].startswith('Bram has survived')
    assert bram['privateObjective'] == BRAM_OBJECTIVE
    assert bram['secret'] == BRAM_SECRET
    assert sable['biography'].startswith('Sable reads terrain')
    assert sable['privateObjective'] == SABLE_OBJECTIVE
    assert sable['secret'] == SABLE_SECRET

    human = state['actors']['humans'][0]
    view = engine.get_game_view(created['sessionId'], actor_id=human['id'])
    serialized = json.dumps(view, ensure_ascii=False)
    assert BRAM_SECRET not in serialized
    assert SABLE_SECRET not in serialized
    assert BRAM_OBJECTIVE not in serialized
    assert SABLE_OBJECTIVE not in serialized


def test_v280_materialized_cast_specific_prompt_is_used_per_companion() -> None:
    created = engine.create_game_session({
        'campaignName': 'v280 cast prompt wiring',
        'worldId': 'emberfall_low_fantasy',
        'rulesetId': 'd20_light',
        'castId': 'frontier_company',
        'scenarioId': 'breach_at_burn_scar',
        'humanPlayers': 1,
        'aiPlayers': 2,
        'npcEnabled': False,
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'language': 'fr',
        'seed': 27501,
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'customPromptBundle': {'sceneStats': {'clockTarget': 12}},
    })
    state = created['state']
    calls: list[dict] = []

    with patch.object(engine, 'call_chat_provider', _scripted_provider(calls)):
        for actor in state['actors']['aiPlayers']:
            engine._auto_text_for_actor(state, actor)

    ai_calls = [row for row in calls if 'Return one short third-person action line' in row['user']]
    assert len(ai_calls) == 2
    sable_call = next(row for row in ai_calls if 'Actor: Sable' in row['user'])
    bram_call = next(row for row in ai_calls if 'Actor: Bram' in row['user'])
    assert 'dry-humored scout' in sable_call['system']
    assert 'loyal shield-bearer' not in sable_call['system']
    assert 'loyal shield-bearer' in bram_call['system']
    assert 'dry-humored scout' not in bram_call['system']


def test_v280_companion_prompt_uses_own_private_motive_and_public_peer_trajectory_only() -> None:
    created = _custom_session()
    state = created['state']
    bram, sable = state['actors']['aiPlayers']
    engine._record_actor_behavior_choice(state, actor=bram, text='Bram couvre la sortie nord.', action_kind='resist', source='fixture')
    engine._record_actor_behavior_choice(state, actor=sable, text='Sable inspecte la galerie haute.', action_kind='search', source='fixture')
    calls: list[dict] = []

    with patch.object(engine, 'call_chat_provider', _scripted_provider(calls)):
        engine._auto_text_for_actor(state, bram)

    prompt = next(row['user'] for row in calls if 'Actor: Bram' in row['user'])
    assert BRAM_OBJECTIVE in prompt
    assert BRAM_SECRET in prompt
    assert SABLE_OBJECTIVE not in prompt
    assert SABLE_SECRET not in prompt
    assert 'Your recent choices:' in prompt
    assert 'Bram couvre la sortie nord.' in prompt
    assert "Other companions' latest visible choices:" in prompt
    assert 'Sable inspecte la galerie haute.' in prompt
    assert 'agreement is optional' in prompt


def test_v280_five_round_trajectory_keeps_distinct_companion_choices_without_extra_behavior_calls() -> None:
    created = _custom_session(seed=27501)
    session_id = created['sessionId']
    human_id = created['state']['actors']['humans'][0]['id']
    calls: list[dict] = []
    human_round = 0
    guard = 0

    with patch.object(engine, 'call_chat_provider', _scripted_provider(calls)):
        while True:
            state = engine.get_game_session(session_id)['state']
            turn_state = state['runtimeTurnState']
            if int(turn_state.get('round') or 1) >= 6 and str(turn_state.get('activeActorId') or '') == human_id:
                break
            guard += 1
            assert guard < 80
            reaction = turn_state.get('reactionWindow') if isinstance(turn_state.get('reactionWindow'), dict) else {}
            if reaction.get('open'):
                engine.submit_reaction(session_id, {'skip': True})
                continue
            active_id = str(turn_state.get('activeActorId') or '')
            actor = engine._get_actor_by_id(state, active_id) or {}
            if str(actor.get('type') or '') == 'human':
                human_round += 1
                engine.submit_action(session_id, {
                    'actorId': active_id,
                    'actionId': 'freeform',
                    'expressionClass': 'declared_intent',
                    'text': f'Round {human_round}: on fonce par l’entrée principale, suivez-moi sans perdre de temps.',
                })
            else:
                engine.advance_ai_table(session_id, steps=1)

    final = engine.get_game_session(session_id)['state']
    assert final['runtimeTurnState']['round'] >= 6
    history_ai = [
        row for row in final['history']
        if row.get('type') == 'ai' and (row.get('details') or {}).get('messageClass') == 'ai_turn_action'
    ]
    bram_actions = [str(row.get('text') or '') for row in history_ai if row.get('speaker') == 'Bram']
    sable_actions = [str(row.get('text') or '') for row in history_ai if row.get('speaker') == 'Sable']
    assert len(bram_actions) >= 5
    assert len(sable_actions) >= 5
    assert any(('refus' in text.lower()) or ('oppose' in text.lower()) for text in bram_actions[:5])
    assert all(any(token in text.lower() for token in ('retrait', 'porte', 'protect', 'couvr', 'ligne', 'retour', 'arrière')) for text in bram_actions[:5])
    assert all(any(token in text.lower() for token in ('galerie', 'archive', 'coursive', 'trappe', 'issue', 'route')) for text in sable_actions[:5])
    assert len(set(bram_actions[:5])) == 5
    assert len(set(sable_actions[:5])) == 5

    runtime = final['actorBehaviorRuntime']['actors']
    assert runtime['ai_bram']['choiceCount'] >= 5
    assert runtime['ai_sable']['choiceCount'] >= 5
    assert len(runtime['ai_bram']['recentChoices']) == 4
    assert len(runtime['ai_sable']['recentChoices']) == 4

    ai_prompts = [row['user'] for row in calls if 'Return one short third-person action line' in row['user']]
    assert len(ai_prompts) == len(history_ai)
    # No extra critic/judge call was introduced: one companion-generation call
    # per actual AI turn remains the behavioral path.
    assert sum('Character agency:' in prompt for prompt in ai_prompts) == len(ai_prompts)
    later_bram = [prompt for prompt in ai_prompts if 'Actor: Bram' in prompt][1:]
    later_sable = [prompt for prompt in ai_prompts if 'Actor: Sable' in prompt][1:]
    assert all('Your recent choices:' in prompt for prompt in later_bram)
    assert all('Your recent choices:' in prompt for prompt in later_sable)
    assert all(SABLE_SECRET not in prompt for prompt in later_bram)
    assert all(BRAM_SECRET not in prompt for prompt in later_sable)

    # Private motives can be copied into canonical memory/context summaries.  The
    # player projection must still scrub those derived copies after a long run.
    human_view = engine.get_game_view(session_id, actor_id=human_id)
    serialized_view = json.dumps(human_view, ensure_ascii=False)
    assert BRAM_SECRET not in serialized_view
    assert SABLE_SECRET not in serialized_view
    assert BRAM_OBJECTIVE not in serialized_view
    assert SABLE_OBJECTIVE not in serialized_view



def test_v280_background_companion_and_npc_effects_no_longer_double_act_by_default() -> None:
    default_session = _custom_session(seed=28008)
    default_state = default_session['state']
    human = default_state['actors']['humans'][0]
    default_calls: list[dict] = []
    effect_calls = {'companion': 0, 'npc': 0}

    def fake_companion(*args, **kwargs):
        effect_calls['companion'] += 1
        return None

    def fake_npc(*args, **kwargs):
        effect_calls['npc'] += 1
        return None

    with patch.object(engine, 'call_chat_provider', _scripted_provider(default_calls)), \
         patch.object(engine, '_companion_support_turn', fake_companion), \
         patch.object(engine, '_npc_pressure_turn', fake_npc):
        engine.submit_action(default_session['sessionId'], {
            'actorId': human['id'],
            'actionId': 'freeform',
            'expressionClass': 'declared_intent',
            'text': 'Je sécurise mon propre angle et laisse chacun agir à son tour.',
        })

    assert effect_calls == {'companion': 0, 'npc': 0}

    legacy_session = _custom_session(seed=28009, behavior={'backgroundActorEffects': 'ambient_legacy'})
    legacy_human = legacy_session['state']['actors']['humans'][0]
    with patch.object(engine, 'call_chat_provider', _scripted_provider([])), \
         patch.object(engine, '_companion_support_turn', fake_companion), \
         patch.object(engine, '_npc_pressure_turn', fake_npc):
        engine.submit_action(legacy_session['sessionId'], {
            'actorId': legacy_human['id'],
            'actionId': 'freeform',
            'expressionClass': 'declared_intent',
            'text': 'Je sécurise mon propre angle et laisse chacun agir à son tour.',
        })

    assert effect_calls == {'companion': 1, 'npc': 1}

def test_v280_gm_direct_prompt_follows_bifurcation_and_commits_failure_without_extra_call() -> None:
    created = _custom_session(seed=28006)
    state = created['state']
    human = state['actors']['humans'][0]
    calls: list[dict] = []
    failure = engine.TurnResolution(
        action_kind='parley',
        roll={'formula': '1d20', 'total': 3, 'band': 'failure'},
        progress_delta=0,
        threat_delta=1,
        outcome='failure',
        guidance='The public negotiation exposes the group and closes the covert route.',
        details={},
    )

    with patch.object(engine, 'call_chat_provider', _scripted_provider(calls)):
        text, _ = engine._produce_gm_response(
            state,
            actor=human,
            actor_name=human['name'],
            action_text='J’abandonne l’infiltration : je me présente publiquement et tente de négocier avec les gardes.',
            resolution=failure,
        )

    assert text
    assert len(calls) == 1
    prompt = calls[0]['user']
    assert 'Player-direction authority:' in prompt
    assert 'not a required route' in prompt
    assert 'follow a viable player branch' in prompt
    assert 'Consequence discipline:' in prompt
    assert 'mechanical outcome is canonical' in prompt
    assert 'must not be cosmetically reset' in prompt
    assert 'J’abandonne l’infiltration' in prompt


def test_v280_legacy_policy_can_disable_new_independence_and_branch_cues() -> None:
    created = _custom_session(
        seed=28007,
        behavior={
            'gmTurnPipeline': 'direct',
            'conversationResponseMode': 'recipient_first',
            'gmOverlayOnManualContinue': True,
            'companionAgencyMode': 'supportive_legacy',
            'companionDiversityGuard': False,
            'backgroundActorEffects': 'ambient_legacy',
            'gmBranchPolicy': 'scenario_guided_legacy',
            'gmFailurePolicy': 'soft_failure_legacy',
        },
    )
    state = created['state']
    bram = state['actors']['aiPlayers'][0]
    human = state['actors']['humans'][0]
    calls: list[dict] = []

    with patch.object(engine, 'call_chat_provider', _scripted_provider(calls)):
        engine._auto_text_for_actor(state, bram)
        engine._produce_gm_response(
            state,
            actor=human,
            actor_name=human['name'],
            action_text='Je change complètement de plan.',
            resolution=engine.TurnResolution('freeform', None, 0, 1, 'failure', 'The plan fails.', {}),
        )

    ai_prompt = next(row['user'] for row in calls if 'Actor: Bram' in row['user'])
    gm_prompt = next(row['user'] for row in calls if 'GM system must do' in row['user'])
    assert 'Character agency:' not in ai_prompt
    assert 'Player-direction authority:' not in gm_prompt
    assert 'Consequence discipline:' not in gm_prompt
