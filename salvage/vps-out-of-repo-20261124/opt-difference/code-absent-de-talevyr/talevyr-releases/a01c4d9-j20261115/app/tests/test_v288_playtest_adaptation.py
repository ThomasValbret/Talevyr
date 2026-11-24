from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TEST_DB = Path('/tmp/graphwrite_rpg_v288.db')
TEST_DB.unlink(missing_ok=True)
os.environ['DB_PATH'] = str(TEST_DB)
os.environ.pop('GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY', None)

import branch_demo.engine as engine
from db.database import init_db


def _session(*, ruleset_id: str = 'graphwrite_adventure', ai_players: int = 2, npc_enabled: bool = False, profile: str = 'economy'):
    TEST_DB.unlink(missing_ok=True)
    init_db()
    payload = {
        'campaignName': 'v288 playtest adaptation',
        'humanPlayers': 1,
        'aiPlayers': ai_players,
        'npcEnabled': npc_enabled,
        'npcDensity': 'low',
        'stagedLaunch': False,
        'gmMode': 'ai_gm',
        'provider': 'ollama',
        'model': 'qa-model',
        'providerValidationOk': True,
        'generationCostPolicy': {'profile': profile},
        'rulesetId': ruleset_id,
        'worldId': 'sunfall_realms_high_fantasy',
        'language': 'fr',
        'seed': 288,
        'customPromptBundle': {'sceneStats': {'clockTarget': 30}},
    }
    if ai_players:
        payload['aiCharacterRoster'] = [
            {'id': 'ai_bram', 'name': 'Bram', 'role': 'shield-bearer', 'temperament': 'prudent et protecteur', 'privateObjective': 'Protéger le groupe sans bloquer toute progression.'},
            {'id': 'ai_sable', 'name': 'Sable', 'role': 'scout', 'temperament': 'curieuse et audacieuse', 'privateObjective': 'Trouver l’accès aux archives avant les rivaux.'},
        ][:ai_players]
    return engine.create_game_session(payload)


def test_v288_reference_rules_autoselect_thematically_compatible_scenario_and_cast():
    state = _session()['state']
    content = state['content']
    assert content['world']['id'] == 'sunfall_realms_high_fantasy'
    assert content['ruleset']['id'] == 'graphwrite_adventure'
    assert content['cast']['id'] == 'sunfall_adventuring_band'
    assert content['scenario']['id'] == 'vault_under_sapphire_way'


def test_v288_economy_fallback_opening_stays_in_table_language_and_hides_internal_front_placeholders():
    state = _session(ai_players=0)['state']
    openings = [row for row in state['history'] if row.get('source') == 'opening_scene_frame']
    assert len(openings) == 1
    text = openings[0]['text']
    assert 'Unshaped pressure' not in text
    assert 'hold leverage' not in text
    assert 'At dawn the old bridge' not in text
    assert 'Reach the vault' not in text
    assert 'The vault wards' not in text
    assert 'La situation' in text


def test_v288_provider_opening_replaces_bootstrap_instead_of_creating_two_openings():
    state = _session(ai_players=0)['state']
    opening = dict(state['openingSceneFrame'])
    opening.update({
        'title': 'Le caveau sous la Voie de Saphir',
        'text': 'La pluie frappe les arches effondrées tandis que le caveau pulse d’une lumière froide.\n\nUne trace fraîche coupe la poussière : quelqu’un vous a précédés, et il faut choisir vite.',
        'certainty': 'provider_framed',
    })
    assert engine._replace_opening_scene_history_event(state, opening) is True
    rows = [row for row in state['history'] if row.get('source') == 'opening_scene_frame']
    assert len(rows) == 1
    assert rows[0]['text'].startswith('La pluie frappe')
    current_location = (state.get('worldMemory') or {}).get('currentLocationId')
    baseline = (((state.get('worldMemory') or {}).get('locations') or {}).get(current_location) or {}).get('baselineText')
    assert str(baseline).startswith('La pluie frappe')


def test_v288_adventure_move_and_assist_respect_no_roll_contract():
    state = _session(ai_players=0)['state']
    actor = state['actors']['humans'][0]
    for action_id in ('move', 'assist'):
        resolution = engine._resolve_turn(state, actor=actor, text=action_id, requested_roll=None, action_kind_hint=action_id)
        assert resolution.roll is None
        assert resolution.outcome == 'automatic action'


def test_v288_structured_ai_prompt_exposes_legal_actions_costs_and_targets():
    state = _session()['state']
    sable = engine._get_actor_by_id(state, 'ai_sable')
    frame = engine._structured_ai_turn_prompt_frame(state, sable)
    assert 'Structured turn:' in frame
    assert 'search' in frame and 'sneak' in frame
    assert 'cost actions:' in frame or 'cost movement:' in frame
    assert 'ai_bram=Bram' in frame
    assert 'ACTION:' in frame and 'TARGET:' in frame and 'TEXT:' in frame


def test_v288_structured_ai_parser_accepts_french_action_text_without_falling_back_to_freeform():
    state = _session()['state']
    sable = engine._get_actor_by_id(state, 'ai_sable')
    parsed = engine._parse_structured_ai_turn_choice(
        state,
        sable,
        'ACTION: search TARGET:  TEXT: Sable fouille les niches du mur pour retrouver le tracé du caveau.',
    )
    assert parsed['actionId'] == 'search'
    assert parsed['text'].startswith('Sable fouille')
    assert parsed['source'] == 'provider_structured_choice'


def test_v288_structured_nonsemantic_action_is_mechanically_clear_without_llm_clarification():
    state = _session(ai_players=0)['state']
    session_id = state['sessionId']
    actor_id = state['runtimeTurnState']['activeActorId']
    out = engine.submit_action(session_id, {
        'actorId': actor_id,
        'actionId': 'move',
        'expressionClass': 'declared_intent',
        'text': 'Je gagne le couvert derrière le pilier brisé.',
    })
    clarity = ((out['state'].get('clarificationRuntime') or {}).get('pending'))
    assert not clarity
    assert (out['state'].get('lastResolution') or {}).get('actionKind') == 'move'
    assert not (out['state'].get('lastResolution') or {}).get('roll')


def test_v288_freeform_rules_do_not_push_ai_into_structured_action_protocol():
    state = _session(ruleset_id='graphwrite_freeform', ai_players=1)['state']
    actor = state['actors']['aiPlayers'][0]
    assert engine._structured_ai_turn_prompt_frame(state, actor) == ''


def test_v288_economy_charges_pre_action_ai_decision_to_upcoming_turn_and_preserves_gm_slot():
    from branch_demo.generation_cost import reserve_generation_call
    state = _session(ai_players=1)['state']
    # Simulate the completed GM beat of turn 0.
    first_gm = reserve_generation_call(state, phase='live', role='gm_presenter', task_id='gm_turn_0', requested_tokens=200)
    assert first_gm['allowed'] is True
    # The next AI decision happens before submit_action increments state['turn']; it
    # must therefore be charged to t1 rather than colliding with the previous GM.
    decision = reserve_generation_call(state, phase='live', role='companion_director', task_id='decision_turn_1', requested_tokens=120, turn_offset=1)
    assert decision['allowed'] is True
    assert decision['turnKey'].endswith(':t1')
    state['turn'] = 1
    next_gm = reserve_generation_call(state, phase='live', role='gm_presenter', task_id='gm_turn_1', requested_tokens=200)
    assert next_gm['allowed'] is True
