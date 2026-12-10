"""Lot87: one generated rich table, repeated dialogue, restore and actual clock.

Only provider responses are scripted, as in lot83. No seeded relationship or
clock mutation in the integration corridor; no claim about model creativity.
"""
from copy import deepcopy
import json

from test_v132_runtime_rules_kernel import _fresh_client
from test_creative_chain_83 import prepare_rich_game, CAST, PLAN, HISTORY, FACTION, HOOK


def observations(state):
    return state['campaignContinuity']['populationOverlays'].get('socialObservationsByActor', {})


def test_living_generated_table(tmp_path, monkeypatch):
    _fresh_client(tmp_path)
    from branch_demo import engine
    from branch_demo.table_round import hearers
    from branch_demo.world_campaign_layers import reusable_world_document, world_content_fingerprint
    from branch_demo.world_prep_contract import accepted_scenario_document
    sid, seal, prep = prepare_rich_game(engine, monkeypatch)
    engine.advance_lobby_phase(sid, manager_code='MJ83', phase='ready_check')
    engine.advance_lobby_phase(sid, manager_code='MJ83', phase='in_play')
    state = engine._load_session_state(sid)
    alice, bob = [a['id'] for a in state['actors']['humans']]
    local = set(hearers(state, alice))
    assert bob in local
    npc = next(n for n in state['actors']['npcs'] if n['id'] in local and n.get('providerNpcHook') == CAST)
    nid = npc['id']
    others = [n['providerSecret'] for n in state['actors']['npcs']
              if n['id'] != nid and n.get('providerSecret')]
    replies = [
        'Je connais les horaires des ateliers et je peux vous les indiquer.',
        'Les registres sont consultables pendant les heures de travail.',
        'Les artisans se réunissent ici pour discuter de leurs échanges.',
        'Le registre contient les conventions de travail des habitants.',
        'Je me souviens de notre entretien sur les horaires du registre.',
        'Vous êtes libre de rester discuter des métiers locaux.',
    ]
    calls = []
    def answer(state, *, role, cfg, system_prompt, user_prompt, **kwargs):
        assert role == 'npc_director'
        assert CAST in user_prompt and npc['providerSecret'] in user_prompt
        assert all(secret not in user_prompt for secret in others)
        assert 'Accepted world authority (GM backstage' not in user_prompt
        index = len(calls)
        if index >= 2:
            assert 'Your personal social observations' in user_prompt
        calls.append(role)
        return {'text': replies[index]}
    monkeypatch.setattr(engine, '_call_provider_with_runtime_cfg', answer)

    def say(session, actor, target, words):
        before = engine._load_session_state(session)
        result = engine.submit_action(session, {'actorId': actor, 'text': words,
            'expressionClass': 'roleplay_utterance', 'addressedToActorId': target})['state']
        assert result['lastResolution']['phase'] == 'utterance', result['lastResolution']
        assert result['scene']['progress'] == before['scene']['progress']
        assert result['scene']['threat'] == before['scene']['threat']
        assert result['worldContinuityRuntime']['clock'] == before['worldContinuityRuntime']['clock']
        return result

    # No fabricated quest beat: actual questions and replies, two directions.
    before = len(state['history'])
    state = say(sid, alice, nid, 'Merci pour votre accueil.')
    state = say(sid, alice, nid, 'Merci pour ces précisions.')
    state = say(sid, bob, nid, 'Bonjour, comment fonctionnent les ateliers ?')
    state = say(sid, bob, nid, 'Bonjour, où se trouve le registre ?')
    assert len(calls) == 4
    direct = observations(state)[nid]
    assert direct[alice]['directCount'] == 2 and direct[bob]['directCount'] == 2
    assert direct[alice]['directDisposition'] == 'trusting'
    assert direct[bob]['directDisposition'] != 'trusting'
    for reply in replies[:4]:
        assert sum(reply in h.get('text','') for h in state['history'][before:] if h.get('type') == 'npc') == 1
    # Addressing another human leaves the floor with that person, not a model.
    state = say(sid, alice, bob, 'Je préfère discuter avec toi.')
    state = say(sid, bob, alice, 'Je suis disponible pour discuter.')
    assert len(calls) == 4
    assert observations(state)[nid] == direct

    engine.save_game_session(sid, slot_name='living87')
    restored = engine.load_game_slot(sid, slot_name='living87')
    rsid = restored['sessionId']
    assert rsid != sid
    assert observations(restored['state'])[nid] == direct
    assert world_content_fingerprint(reusable_world_document(restored['state'])) == seal
    state = say(rsid, alice, nid, 'Vous souvenez-vous des horaires ?')
    state = say(rsid, bob, nid, 'Merci, je reste un peu.')
    assert len(calls) == 6
    assert observations(state)[nid][alice]['directCount'] == 3
    assert observations(state)[nid][bob]['directCount'] == 3
    assert accepted_scenario_document(state)['openSituation']['premise'] == PLAN
    assert len(prep) == 5
    # Explicit time passage via the real transition path, not fake wall time.
    clock = state['worldContinuityRuntime']['clock']['elapsedMinutes']
    snapshot = deepcopy(observations(state)[nid])
    transitioned = engine.transition_scene(rsid, location=state['scene']['location'],
        reason='La table laisse passer la journée', elapsed_minutes=1440)['state']
    runtime = transitioned['worldContinuityRuntime']
    assert runtime['clock']['elapsedMinutes'] == clock + 1440
    assert runtime['stats']['npcOffscreenActions'] > 0
    assert observations(transitioned)[nid] == snapshot
    assert world_content_fingerprint(reusable_world_document(transitioned)) == seal
    assert len(calls) == 6 and len(prep) == 5
    # Save the actual clock and directional ledger a second time.
    engine.save_game_session(rsid, slot_name='living87-later')
    later = engine.load_game_slot(rsid, slot_name='living87-later')['state']
    assert later['worldContinuityRuntime']['clock'] == runtime['clock']
    assert observations(later)[nid] == snapshot
    assert world_content_fingerprint(reusable_world_document(later)) == seal


def test_private_observation_never_enters_legacy_public_digest(monkeypatch):
    from branch_demo import npc_runtime
    from test_social_dynamics_62 import _state
    state, target, local, *_ = _state()
    npc_runtime.ensure_npc_runtime_state(state)
    prior = deepcopy(target['npcFrame']['relationMemory'])
    marker = 'SECRET_LOT87'
    # Any old public side effect is a failure, even if its output would not
    # contain the exact marker. The real personal observation still runs.
    def forbidden(*args, **kwargs):
        raise AssertionError('private exchange must not dispatch public dramatic machinery')
    for name in ('maybe_promote_npc', 'maybe_emit_npc_beat', 'maybe_emit_npc_relation_propagation',
                 'maybe_emit_npc_rumor', 'maybe_emit_npc_front_conflict', 'maybe_emit_npc_coalition'):
        monkeypatch.setattr(npc_runtime, name, forbidden)
    outcome = npc_runtime.note_npc_interaction(state, npc_id='target', source_actor_id='p1',
        source_actor_name='Alice', text='Merci '+marker, reason='utterance:private_exchange')
    assert outcome['policy'] == 'observation_only'
    assert observations(state)['target']['p1']['directCount'] == 1
    assert marker in observations(state)['target']['p1']['lastDirectSummary']
    assert 'local' not in observations(state)
    assert target['npcFrame']['relationMemory'] == prior
    assert marker not in json.dumps(local)


def test_cast_agenda_is_clock_intention_not_automatic_effect():
    from branch_demo.world_continuity import _advance_npcs, _sync_npcs
    state = {'config': {'language': 'fr'}, 'actors': {'npcs': [
        {'id': 'n1', 'name': 'Mira', 'type': 'npc', 'providerAgenda': 'Tenir le registre ouvert',
         'policy': 'Une vieille politique', 'npcFrame': {'initiativeHooks': [
             {'kind': 'threat', 'label': 'Menacer le visiteur'}]}}]}}
    runtime = {'clock': {'elapsedMinutes': 0}, 'stats': {}, 'locations': {}, 'influences': {},
               'currentScene': {'locationId': 'a', 'locationName': 'A'}}
    _sync_npcs(state, runtime)
    row = runtime['npcs']['n1']
    assert row['agenda'] == 'Tenir le registre ouvert'
    events = _advance_npcs(state, runtime, current_minute=row['nextActionAtMinute'])
    assert events[0]['decision'] is None
    assert row['lastOffscreenAction']['effectApplied'] is False
    assert row['lastOffscreenAction']['kind'] == 'agenda_intention'
    assert 'Tenir le registre ouvert' in events[0]['summary']
    assert 'Menacer le visiteur' not in events[0]['summary']
    # Explicit live control remains higher authority than initial cast.
    state['actors']['npcs'][0]['liveControl'] = {'agenda': 'Fermer après le travail'}
    _sync_npcs(state, runtime)
    assert row['agenda'] == 'Fermer après le travail'
