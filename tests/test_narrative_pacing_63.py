"""Narrative pacing: protect human dialogue, distinguish table talk and read actual prose."""
from copy import deepcopy
from types import SimpleNamespace
from branch_demo import engine, table_round as tr


def _state():
    def actor(aid, name, kind='human', place='a', **extra):
        return {'id': aid, 'name': name, 'type': kind, 'currentLocationId': place, **extra}
    return {'scene': {'status': 'active', 'flowMode': 'free', 'locationId': 'a'},
            'lobby': {'phase': 'in_play'},
            'actors': {'humans': [actor('p1','Alice'),actor('p2','Bob')],
                       'aiPlayers': [actor('ai','Sable','ai')],
                       'npcs': [actor('remote','Mira','npc','b'),
                                actor('dead','Dead','npc',conditions=['dead'])]},
            'worldMemory': {'currentSceneNo': 1},
            'tablePacing': {'startedAt': 1, 'readingSeconds': 15},
            'history': []}


def _speech(s, actor_id, target='', kind='roleplay_utterance', text='Bonjour.'):
    return {'type':'player','visibility':'shared','text':text,
            'details': {'actorId': actor_id, 'addressedToActorId': target, 'messageClass': kind,
                        'floorYieldSerial': (s.get('tablePacing') or {}).get('yieldSerial',0),
                        'floorSceneNo': s['worldMemory']['currentSceneNo']}}


def test_human_dialogue_floor_prevents_automatic_dispatch(monkeypatch):
    s=_state()
    s['history'].append(_speech(s,'p1','p2'))
    fake=SimpleNamespace(
        _scene_flow_mode=engine._scene_flow_mode, _get_actor_by_id=engine._get_actor_by_id,
        _load_session_state=lambda sid:s, get_game_session=lambda sid:{'state':s},
        _pending_roll_requests_for_turn_loop=lambda s:[],
        advance_ai_table=lambda *a,**k: (_ for _ in ()).throw(AssertionError('AI must not interrupt')),
    )
    monkeypatch.setattr(tr,'api',lambda:fake)
    monkeypatch.setattr(tr,'blocked_by_human',lambda *a,**k:False)
    monkeypatch.setattr(tr.time,'time',lambda:1000)
    assert tr.awaiting_human_reply(s)
    assert not tr.auto_may_run('lot63')
    assert tr.auto_step('lot63') == {'sessionId':'lot63','advanced':False,'reason':'human_reply'}
    assert tr.pacing_view(s,'lot63')['reason']=='human_reply'
    old=tr.pacing_beat(s)
    s['history'].append(_speech(s,'p2',kind='table_talk',text='Pause hors jeu.'))
    assert tr.pacing_beat(s)==old and tr.awaiting_human_reply(s)
    s['history'].append(_speech(s,'p2',text='Je suis prêt.'))
    assert not tr.awaiting_human_reply(s)
    assert tr.pacing_beat(s)!=old


def test_explicit_yield_and_new_scene_release_floor():
    s=_state()
    s['history'].append(_speech(s,'p1','p2'))
    before=tr.pacing_beat(s)
    s['tablePacing']['yieldSerial']=1
    assert not tr.awaiting_human_reply(s)
    assert tr.pacing_beat(s)!=before
    s['history'].append(_speech(s,'p1','p2'))
    assert tr.awaiting_human_reply(s)
    before=tr.pacing_beat(s)
    s['worldMemory']['currentSceneNo']=2
    assert not tr.awaiting_human_reply(s)
    assert tr.pacing_beat(s)!=before


def test_reading_pause_counts_only_new_visible_narration():
    s=_state()
    s['history']=[{'type':'gm','text':'ancien '*300,'visibility':'shared'}]
    tr.mark_reading_pause(s,history_start=1,now=100)
    assert 'readUntil' not in s['tablePacing']
    s['history'].extend([{'type':'gm','text':'secret '*300,'visibility':'gm'},
                         {'type':'player','text':'parole '*300,'visibility':'shared'},
                         {'type':'npc','text':'réponse '*10,'visibility':'actors','actorIds':['p1']}])
    tr.mark_reading_pause(s,history_start=1,now=100)
    assert s['tablePacing']['readUntil']==115
    s['history'].append({'type':'gm','text':'narration '*200,'visibility':'shared'})
    tr.mark_reading_pause(s,history_start=4,now=110)
    assert s['tablePacing']['readUntil']==190
    tr.mark_reading_pause(s,history_start=5,now=120)
    assert s['tablePacing']['readUntil']==190


def test_real_conversation_router_keeps_human_and_rejects_remote_or_dead_targets():
    s=_state()
    actor=s['actors']['humans'][0]
    for target,expected in [('p2','human_recipient'),('remote','recipient_not_present'),('dead','recipient_not_present')]:
        result=engine._append_conversation_reaction(s,actor=actor,actor_name='Alice',text='Bonjour.',
                     player_intent={'expressionClass':'roleplay_utterance','addressedToActorId':target})
        assert result['responseRoute']==expected
        assert not result['gmText'] and not result['responderText']
    assert engine._conversation_candidate_responder(s,actor_id='p1',player_intent={'addressedToActorId':'ai'})['id']=='ai'
    assert set(tr.hearers(s,'p1'))=={'p1','p2','ai'}
